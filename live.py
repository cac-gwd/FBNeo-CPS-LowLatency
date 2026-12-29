"""Two-player testing only. Bind loopback or an explicitly selected private IPv4."""
from net import *
import ipaddress
from channel import Channel,clock,HZ
import csv,experiment
from sim import source,Link,position,Counter,statistics
def status(message):
    print(message,flush=True)
def cancelled():return False
def local(addr):
    ip=ipaddress.IPv4Address(addr)
    if not ip.is_loopback:
        raise ValueError("Loopback only")
    return str(ip)
def recv(sock):
    try:return sock.recvfrom(256)
    except (BlockingIOError,TimeoutError,socket.timeout):return None,None
    except OSError as ex:
        if ex.winerror==10040:return None,None
        raise
def handshake(sock,addr,role,code,meta,delay,n,expected=None):
    nonce=secrets.token_bytes(16)
    desc=b'HSF2J03'+bytes([delay])+struct.pack('!I',n)+meta
    pair=None
    if addr:sock.sendto(tag(code,b'G'+nonce+desc),addr)
    deadline=time.monotonic()+18
    sock.settimeout(.15)
    while time.monotonic()<deadline:
        if cancelled():raise InterruptedError()
        p,src=recv(sock)
        if not p:
            if role:sock.sendto(tag(code,b'G'+nonce+desc),addr)
            continue
        if expected and src!=expected:continue
        if addr and src!=addr:continue
        if len(p)<49 or not hmac.compare_digest(tag(code,p[:-32]),p):continue
        if not role and p[:1]==b'G':
            if p[17:-32]!=desc:raise ValueError('sync identity mismatch')
            addr=src
            pair=p[1:17]+nonce
            sock.sendto(tag(code,b'H'+pair+desc),addr)
        elif role and p.startswith(b'H'+nonce):
            if len(p)!=65+len(desc) or p[33:-32]!=desc:raise ValueError('sync identity mismatch')
            pair=p[1:33]
            sock.sendto(tag(code,b'A'+pair),addr)
            break
        elif not role and addr and hmac.compare_digest(p,tag(code,b'A'+pair)):break
    else:raise TimeoutError('handshake')
    sock.connect(addr);sock.setblocking(False)
    if role:
        for _ in range(2):sock.send(tag(code,b'A'+pair))
    return hmac.digest(code,pair+desc,'sha256')
class Live(Engine):
 def advance(self,v):
    if self.next-self.known>=8:raise TimeoutError('limit')
    start=time.perf_counter()
    i=self.next
    self.local[i]=v
    other=queue(2,i,0)
    mask=(v<<(12*self.role))|(other<<(12*(1-self.role)))
    self.inputs[self.next]=mask
    started=struct.unpack_from('<q',self.w.buf,96)[0]
    s,image=experiment.preview(self.w,7 if self.hidden else 6,mask,self.role,self.pending)
    self.images.append(image)
    if not self.hidden:
        stamp=struct.unpack_from('<q',self.w.buf,160)[0]
        if self.last_present and stamp>self.last_present:
            self.gaps.append((stamp-self.last_present)*1000/HZ)
        self.last_present=stamp
    if self.metrics is not None:
        _,_,_,_,use,draw,_,done,present=struct.unpack_from('<9q',self.w.buf,96)
        check_time=struct.unpack_from("<q",self.w.buf,556*4)[0]
        save,future,restore,verify=struct.unpack_from('<4q',self.w.buf,548*4)
        self.metrics.append(tuple(v*1000/HZ for v in (draw-use,save,future,restore,verify,check_time,present-started,done-started)))
    if s[0]!=i+1:raise RuntimeError('frame clock')
    inp0,inp1,aw,pw,use,draw,paint,done=struct.unpack_from('<8q',self.w.buf,96)
    self.channel.use(i,use/HZ)
    if self.hidden:inp0=inp1=use;aw=pw=paint=done=0
    elif done>started>0:self.render_times.append((done-started)*1000/HZ)
    for label,t in [('poll',inp1-inp0),('audio_wait',aw),('pace',pw),('driver_video',draw-use),('paint',done-paint)]:
        self.channel.mark(label+'_ms',t*1000/HZ)
    self.channel.logevent(i,'local_use',use/HZ)
    self.history[i]=(s[1],s[3],s[4])
    self.next+=1
    self.step.append((time.perf_counter()-start)*1000)
def play(w,sock,key,role,delay,n,auto,lag=0,cfg=None):
    cfg=cfg or dict(rtt=lag*2)
    with Channel(sock,key,role,n,cfg) as ch:
        return run_peer(w,sock,key,role,delay,n,auto,cfg,ch)
def run_peer(w,sock,key,role,delay,n,auto,cfg,ch):
    diagnostic=cfg.get("diagnostic")
    e=Live(w,role)
    e.channel=ch
    e.hidden=bool(cfg.get('hidden_bot'))
    if e.hidden and (auto or not ch.local or cfg.get('focus') is not False or cfg.get('volume')!=0 or
                     cfg.get('mode') not in ('auto','none','idle','low','guard','walk','jump','jab','fire','mix','pressure')):
        raise ValueError('only a muted loopback bot may run without presentation')
    # One bounded array of QPC durations for end-of-session diagnostics.
    from array import array
    e.render_times=array('d')
    e.last_present=0
    e.gaps=[]
    depth=cfg.get('ra',0)
    experiment.configure(w,depth,auto and cfg.get('verify_ra',False))
    e.pending=()
    e.images=[]
    study=bool(ch.local and cfg.get('study'))
    observations=[]
    e.metrics=[] if (auto or study or (ch.local and cfg.get('lab_metrics'))) and not e.hidden else None
    lead=deque(maxlen=48);corrections=0;adjust_at=-1;defer=0
    waiting=set();frame_max=[];prev_count=0;max_gap=0
    controller=psutil.Process()
    def cpu():
        a=controller.cpu_times()
        return a.user+a.system
    cpu0=cpu()
    recent=deque([0]*12,maxlen=12)
    localq=deque([0]*delay)
    mode=cfg.get('mode','auto' if auto else 'stick')
    link=ch.sim
    e.inputs={};shown=[];submitted=[];device=[];checks=0;held=cfg.get("hold",0)
    progress=cfg.get("progress")
    proc=psutil.Process(w.p.pid)
    def sample():
        t=proc.cpu_times()
        return [round(time.perf_counter()-start,3),round(t.user+t.system,3),round(proc.memory_info().rss/1048576,2)]
    samples=[];ticks=[];work=[];pings=ch.ping;ping_at=0;waittime=0;stall=False;last_rb=0;prev_roll=0
    sound_misses=0;prevwrites=0
    if e.hidden:
        from sim import hide_bot
        hide_bot(w.p.pid)
    elif 'focus' in cfg:position(w.p.pid,cfg['focus'])
    if 'tile' in cfg:position(w.p.pid,True,cfg['tile'])
    view_check={}
    if study and cfg.get('view_mode') and not e.hidden:
        from surface import check
        view_check=check(w.p.pid,cfg['view_mode'])
    e.confirm([0]*delay)
    pauses=0
    start=last=prev_loop=time.perf_counter()
    samples.append(sample());boundary_time=start
    # Same nominal cadence as RunPacePresent. Keep localhost simulation and
    # GGPO confirmation independent of the occluded window / WASAPI callback.
    period=w.initial[-2]/struct.unpack_from('<I',w.buf,44)[0] if e.hidden else 0
    # Only the isolated bot shares the same QPC domain. Align its send phase
    # to that of the visible worker, not to packet arrival (which includes RTT).
    # Never move the foreground input poll, seek ahead, or skip a frame.
    bot_phase=deque(maxlen=16)
    phase_steps=0
    deadline=start
    def final_metrics():
        # Completed confirmed prefix only. Never call with speculative tail.
        end=max(0,min(e.known,e.next,len(e.history))-depth)
        end=min(end,len(e.images))
        wrong=sum(e.images[j]!=e.history[j+depth][2] for j in range(end) if j+depth in e.history)
        # Exclude connection/startup from the work budget; report skipped count.
        times=e.render_times[120:]
        return dict(display_interval_ms=pct(e.gaps),display_max_ms=round(max(e.gaps,default=0),4),
                    render_ms=pct(times),render_n=len(times),render_max_ms=round(max(times,default=0),4),
                    deadline_over=sum(t>100000/w.initial[-1] for t in times),
                    video_checked=end,video_diff=wrong,confirmed=min(e.known,e.next))
    def cadence():
        return dict(hidden=e.hidden,phase_steps=phase_steps,presented=len(e.gaps)+int(bool(e.last_present)),
                    interval_ms=pct(e.gaps),max_ms=round(max(e.gaps,default=0),3),
                    above25=sum(g>25 for g in e.gaps),above40=sum(g>40 for g in e.gaps),
                    settled_above25=sum(g>25 for g in e.gaps[120:]),
                    settled_max_ms=round(max(e.gaps[120:],default=0),3),
                    first_long=[j+2 for j,g in enumerate(e.gaps) if g>25][:10],
                    checks=checks,frames=e.next,deepest=max(e.roll,default=0),
                    rb5plus=sum(d>=5 for d in e.roll),corrections=corrections,
                    wait_ms=round(waittime*1000,2),empty=empty)
    final=None;peer_final=None
    claims={};done=False;got=-1;sampled=-1;waits=0;lastsent=-1
    local_stamps=deque([None]*delay)
    use_times=[];present_times=[]
    result_status="completed"
    empty=errors=0
    try:
        while True:
            if cancelled():raise InterruptedError()
            if e.hidden and sampled!=e.next and e.next<n:
                remaining=deadline-time.perf_counter()
                if remaining>0:time.sleep(remaining)
                deadline=max(deadline,time.perf_counter()-period)+period
            now=time.perf_counter()
            if now-prev_loop>.12:pauses+=1
            prev_loop=now
            if now-last>4:raise TimeoutError('no peer progress')
            i=e.next
            if i<n and sampled!=i:
                sampled=i
                t0,t1=struct.unpack_from('<qq',w.buf,96)
                if e.hidden:t0=t1=int(clock()*HZ)
                ch.logevent(i,'input_start',t0/HZ);ch.logevent(i,'input_end',t1/HZ)
                v=source(mode,i,role,w.buf)
                ch.logevent(i,"sample",clock())
                recent.appendleft(v);localq.append(v)
                local_stamps.append(t0)
            cf=min(e.next,e.known)-1
            if sampled!=lastsent or now-sent>.012:
                payload=PACK.pack(b'RBL1',role,1,sampled,cf,crc(e.history[cf]) if cf>=0 else 0,*recent)
                ch.logevent(sampled,'generated',clock())
                if sampled!=lastsent:ch.mark('sample_to_packet_ms',(clock()-t1/HZ)*1000)
                ch.send(payload,sampled,got);lastsent=sampled;sent=now
            for pkt,meta in ch.drain():
                if i<n and pkt==tag(key,b'bye'):raise ConnectionAbortedError('disconnected')
                if len(pkt)==70 and pkt.startswith(b'finish') and hmac.compare_digest(pkt,tag(key,pkt[:-32])):
                    peer_final=pkt;continue
                z=parse(key,pkt,role,i+8,n)
                if not z:continue
                f,cframe,check,inputs=z
                if cframe>=0:
                    if claims.setdefault(cframe,check)!=check:raise ValueError('conflicting checksum')
                released,seen,tx=meta
                ch.logevent(f,'process',clock())
                ch.mark('released_to_process_ms',1000*(clock()-released))
                if f+delay-i>8:continue
                if e.hidden and cfg.get('align_bot',True) and f>got and i<1500 and f<=i and i-f<=7:
                    skew=clock()-tx-(i-f)*period
                    if abs(skew)<period*1.5:
                        bot_phase.append(skew)
                        if len(bot_phase)==16:
                            delta=statistics.median(bot_phase)
                            if abs(delta)>.001:
                                deadline-=max(-.002,min(.002,delta))
                                phase_steps+=1
                            bot_phase.clear()
                if f>got and seen>=0:
                    # Both transit directions contribute. Half their difference approximates lead.
                    ahead=(i-f-(f-seen)+1)/2
                    lead.append(ahead)
                    ch.mark('lead_f',ahead)
                    max_gap=max(max_gap,abs(ahead))
                got=max(got,f)
                end=min(n,f+delay+1)
                if end>e.known:
                    if f+delay-e.known>=12:raise TimeoutError('input gap')
                    for j in range(e.known,end):ch.received[j]=tx
                    ch.logevent(f,'queue',clock())
                    e.confirm([inputs[f+delay-j] for j in range(e.known,end)])
                    last=now
            for j in list(claims):
                if j<min(e.next,e.known):
                    if crc(e.history[j])!=claims.pop(j):raise ValueError(('desync',j))
                    checks+=1
            if i==n and e.known==n:
                if final is None:
                    digest=hashlib.sha256()
                    for j in range(n):digest.update(struct.pack('!III',*e.history[j]))
                    final=tag(key,b'finish'+digest.digest())
                sock.send(final)
                if peer_final is not None:
                    if not hmac.compare_digest(final,peer_final):raise ValueError('final desync')
                    for _ in range(3):sock.send(final)
                    break
            if cfg.get('balance',True) and len(lead)==48 and i>=adjust_at and statistics.mean(lead)>cfg.get("lead_limit",0.5) and i<n:
                if e.hidden:deadline+=.004
                else:struct.pack_into('<I',w.buf,84,4000)
                adjust_at=i+24;corrections+=1
                lead.clear()
            if now<defer or i==n or i-e.known>=8 or i-got>8:
                waiting.add(i)
                waits+=1;time.sleep(.001);waittime+=time.perf_counter()-now;continue
            if cfg.get("stall") and i==190:time.sleep(cfg["stall"]/1000)
            if cfg.get('ppm'):
                struct.pack_into('<I',w.buf,84,min(4000,struct.unpack_from('<I',w.buf,84)[0]+round(cfg['ppm']*.01677)))
            if cfg.get('slow') and i%120==119:time.sleep(cfg['slow']/1000)
            ch.mark("unknown_f",max(0,i+1-e.known))
            frame_max.append(max(e.roll[prev_count:],default=0));prev_count=len(e.roll)
            if ch.trace:ch.log.append((i,"frame_peer_unknown_depth",f"{got}/{max(0,i+1-e.known)}/{frame_max[-1]}"))
            current=localq.popleft()
            e.pending=localq
            if study and cfg.get('capture') and not e.hidden:observations.append(e.known)
            e.advance(current)
            stamp=local_stamps.popleft()
            if stamp and diagnostic is not None:
                use=struct.unpack_from('<q',w.buf,128)[0]
                present=struct.unpack_from('<q',w.buf,160)[0]
                if use>stamp:use_times.append(1000*(use-stamp)/HZ)
                if present>stamp:present_times.append(1000*(present-stamp)/HZ)
            endtime=time.perf_counter()
            ticks.append(1000*(endtime-boundary_time));boundary_time=endtime
            work.append((endtime-now)*1000)
            shown.append(e.history[i])
            writes,empty,errors,out_hash,delivery=struct.unpack_from('<5I',w.buf,64)
            submitted.append(delivery)
            if not e.hidden and writes!=prevwrites+1:sound_misses+=1
            prevwrites=writes
            device.append(out_hash)
            if i%60==59:
                sec=endtime-start
                rtt=round(statistics.median(pings[-10:]),1) if pings else None
                jitter=round(statistics.pstdev(pings[-10:]),1) if pings else None
                line=f'P{role+1} {i+1}F  {(i+1)/sec:.2f} fps   D{delay}F  RA{depth}F  RB {len(e.roll)} Max {max(e.roll,default=0)}F'
                detail=f'  RTT {rtt}±{jitter} ms  simDrop {link.dropped/max(1,link.count):.1%}  RB/s {len(e.roll)-prev_roll} last {e.roll[-1] if e.roll else 0}F  Δ{i-got}F  waits {waits}  checks {checks}'
                if not ch.local:
                    detail=detail.replace(f'  simDrop {link.dropped/max(1,link.count):.1%}', '')
                if cfg.get("stats",1):status(line+(detail if cfg.get("stats")==2 else ""))
                if diagnostic is not None:
                    diagnostic.update(frame=i+1,fps=round((i+1)/sec,3),rollbacks=len(e.roll),maximum=max(e.roll,default=0),
                        checks=checks,delay=delay,hold=held,rtt=rtt,jitter=jitter,empty=empty,errors=errors,waits=waits)
                prev_roll=len(e.roll)
                if i%1800==1799:
                    samples.append(sample())
                    # Never block a manual game on filesystem writes at frame 1800.
                    if study and n>=30000:
                        print('frame',role,i+1,checks,len(e.roll),empty,errors,samples[-1],flush=True)
                    if progress and auto:
                        try:Path(progress).write_text(json.dumps([i+1,checks,len(e.roll),empty,errors,samples[-1]]))
                        except OSError:pass
        digest=hashlib.sha256()
        for i in range(n):digest.update(struct.pack('!IIII',*e.history[i],e.inputs[i]))
        failed,paint=struct.unpack_from('<II',w.buf,56)
        if failed or paint!=(0 if e.hidden else n):raise RuntimeError('presentation count')
        samples.append(sample())
        changed=[i for i in range(n) if shown[i][1]!=e.history[i][1]]
        contact={}
        if mode=='contact':
            for j in range(2243,2251):
                contact[j]=dict(predicted=shown[j][1],confirmed=e.history[j][1],submitted=submitted[j+held],wasapi=device[j+held])
        if ch.trace and progress:
            with Path(progress).with_suffix('.csv').open('w',newline='') as stream:
                writer=csv.writer(stream);writer.writerow(['frame','event','ms_from_start_or_values']);writer.writerows(ch.log)
        runs=[];length=0
        for j in range(held,n):
            if submitted[j]!=e.history[j-held][1]:length+=1
            elif length:runs.append(length);length=0
        if length:runs.append(length)
        # Optional loopback proof, computed after play. The first image was submitted
        # to the renderer; the second is the corrected frame after rollback.
        proof={}
        if auto and ch.local and cfg.get('check_images'):
            proof['images']={f:(shown[f-1][2],e.history[f-1][2]) for f in cfg['check_images']}
        overview=dict(ra=depth,video=experiment.compare(e.images,e.history,depth),
                      av_frames=depth+held,verified=bool(auto and cfg.get('verify_ra',False)))
        if study:
            if e.metrics and len(e.gaps)==n-1:
                from depth_report import aggregate
                overview['by_depth']=aggregate(e.metrics,e.gaps,frame_max,e.cost,e.roll,e.images,e.history,depth,100000/w.initial[-1],w.initial[2]>=4194304)
            overview['surface']=view_check
            overview['page_stats']=struct.unpack_from('<16Q',w.buf,600*4)
            overview['hz']=HZ
            overview['oracle']=digest.hexdigest()
            if observations:
                overview['diffs']=[[i,observations[i],x,e.history[i+depth][2]] for i,x in enumerate(e.images[:n-depth]) if x!=e.history[i+depth][2]]
            for offset in (2200,):
                if n>offset+depth:
                    wrong=[i for i in range(offset,n-depth) if e.images[i]!=e.history[i+depth][2]]
                    starts=[i for j,i in enumerate(wrong) if not j or wrong[j-1]!=i-1]
                    ends=[i for j,i in enumerate(wrong) if j+1==len(wrong) or wrong[j+1]!=i+1]
                    overview['combat']=dict(n=n-depth-offset,wrong=len(wrong),runs=len(starts),
                        longest=max((b-a+1 for a,b in zip(starts,ends)),default=0),
                        rb=sum(bool(f) for f in frame_max[offset:]),pcm=sum(i>=offset for i in changed))
        if e.metrics is not None:
            def dist(values):
                return pct(values)+[round(max(values),4)] if values else []
            ms=100000/w.initial[-1]
            for name,offset in [('all',0),('fight',2199)]:
                rows=e.metrics[offset:]
                if not rows:continue
                group={k:dist(list(v)) for k,v in zip(
                    ['normal','save','preview','restore','verify','checksum','present','total'],zip(*rows))}
                both=[v[-1] for j,v in enumerate(rows,offset) if frame_max[j]]
                group.update(over=sum(v[-1]>ms for v in rows),budget=ms,
                             with_rb=dist(both),rb_frames=len(both),over_rb=sum(x>ms for x in both),
                             interval=dist(ticks[offset:]),frames=len(rows),
                             without_rb=dist([v[-1] for j,v in enumerate(rows,offset) if not frame_max[j]]))
                # For staged CPS3 runs only. Treat time after VidPaint as
                # work as well when evaluating total simulation headroom.
                if study and w.initial[2]>=4194304:
                    charged=[v[-1]+v[5] for v in rows]
                    if len(charged)>=30000:
                        group['blocks']=[dist(charged[j:j+9000]) for j in range(0,len(charged),9000)]
                    group.update(plus_hash=dist(charged),over_plus=sum(v>ms for v in charged),
                        charged_rb=dist([v for j,v in enumerate(charged,offset) if frame_max[j]]),
                        charged_plain=dist([v for j,v in enumerate(charged,offset) if not frame_max[j]]),
                        depth_time={d:dist([v for j,v in enumerate(charged,offset) if frame_max[j]==d]) for d in set(frame_max)},
                        after120=dist(charged[max(0,120-offset):]))
                overview[name]=group
            if cfg.get('probe') and ch.local:
                overview['probe']=[e.images[b:b+6] for b in cfg['probe']]
            overview['oracle']=digest.hexdigest()
            overview['rb_ms']=dist(e.cost)
        if e.hidden:
            # Core PCM and images are generated and hashed. No device submission.
            overview['offscreen']=True
        return dict(cadence=cadence(),**overview,**proof,phase_ms=ch.phase(),timing=ch.report(),driver_cpu_pct=round(100*(cpu()-cpu0)/(clock()-ch.start),2),
            max_lead=max_gap,balanced=corrections,wait_frames=len(waiting),depth_pct=pct(e.roll),frame_depth=dict(Counter(frame_max)),
            pcm_longest=max(runs,default=0),pcm_runs=len(runs),contact=contact,checks=checks,depth=dict(Counter(e.roll)),interval=pct(ticks),work=pct(work),over25=sum(v>25 for v in ticks),wait_ms=round(waittime*1000,2),
            inputs=[sum(bool(v>>shift&4095) for v in e.inputs.values()) for shift in (0,12)],
            audio=dict(predicted=len(changed),first=changed[:6],submitted=None if e.hidden else sum(submitted[i]!=e.history[i-held][1] for i in range(held,n)),preconvert=sum(a!=b for a,b in zip(device,submitted)),writes=writes,write_gaps=sound_misses,empty=empty,errors=errors),
            pictures=sum(shown[i][2]!=e.history[i][2] for i in range(n)),pings=pct(pings),ping_sd=round(statistics.pstdev(pings),3) if pings else None,drop=link.dropped,packets=link.count,reordered=link.reorder,samples=samples,
            **e.stats(),role=role,fps=n/(time.perf_counter()-start),frames=n,waits=waits,paint=paint,fail=failed,digest=digest.hexdigest())
    except BaseException as err:
        result_status=('desync' if isinstance(err,ValueError) and 'desync' in str(err)
                       else 'local_cancel' if isinstance(err,InterruptedError)
                       else 'input_gap' if isinstance(err,TimeoutError) and str(err) in ('input gap','limit','8-frame cap')
                       else 'timeout' if isinstance(err,TimeoutError)
                       else 'process_exit' if w.p.poll() is not None
                       else 'emulator' if isinstance(err,RuntimeError)
                       else 'remote_close' if isinstance(err,(ConnectionAbortedError,ConnectionResetError))
                       else 'error')
        raise
    finally:
        elapsed=max(.001,time.perf_counter()-start)
        failures,drawn=struct.unpack_from('<II',w.buf,56)
        final_data=final_metrics()
        active,why,when,crc_id,scans=struct.unpack_from('<5I',w.buf,640*4)
        final_data.update(build='alpha.4-rc1',storage='watch' if active and scans else 'full',
            crc_mode=crc_id,watch_scans=scans,watch_fallback=int(bool(why)),
            fallback_reason=('none','layout','allocation','query','address','reset')[why] if why<=5 else 'unknown',
            fallback_frame=when if why else None)
        for threshold in (25,33,40,50):
            final_data['gap'+str(threshold)]=sum(v>threshold for v in e.gaps)
        if ch.local:final_data['sim_rtt_ms']=cfg.get('rtt',0)
        if progress or 'counters' in cfg:
            record=dict(**cadence(),**final_data,ra=depth,reason=result_status,game=w.game,
                        fps=round(e.next/elapsed,3),rollbacks=len(e.roll),depth_counts=dict(Counter(e.roll)),
                        present_failures=failures,skipped=None if e.hidden else max(0,e.next-drawn),
                        audio_errors=errors,write_gaps=sound_misses,delay=delay,hold=held)
            if ch.local:
                record.update(sim_rtt_ms=cfg.get('rtt',0),ping_ms_p50_p95_p99=pct(pings))
                if e.metrics:
                    charged=[v[-1]+(v[5] if w.initial[2]>=4194304 else 0) for v in e.metrics]
                    record['charged_over']=sum(v>100000/w.initial[-1] for v in charged)
                    for k,vs in zip(('normal','save','preview','restore','verify','checksum','input_present','render_all','charged'),[*zip(*e.metrics),charged]):
                        record[k+'_stats']=pct(vs)+[max(vs)]
            if ch.local and w.game.startswith('sfiii') and os.environ.get('RB_MEASURE_STATE')=='1':
                pg=struct.unpack_from('<16Q',w.buf,600*4)
                record.update(watch_scans=pg[0],watch_fallback=pg[6],copied_pages=pg[3]+pg[4])
            if 'counters' in cfg:cfg['counters'].update(record)
            if progress:
                try:Path(progress).with_suffix(".json").write_text(json.dumps(record))
                except OSError:pass
        if diagnostic is not None:
            diagnostic.update(final_data)
            diagnostic.update(game=w.game,ra=depth,moves=struct.unpack_from('<I',w.buf,192)[0],pauses=pauses,final_gap=e.next-1-got if got>=0 else None,elapsed_s=round(elapsed,3),frame=e.next,
                game_fps=round(e.next/elapsed,3),delay=delay,hold=held,
                ping_ms_p50_p95_p99=pct(pings),probes_received=len(pings),
                jitter_sd_ms=round(statistics.pstdev(pings),3) if pings else None,
                packet_gap_pct=round(100*(1-ch.unique/ch.high),4) if ch.high>0 else None,
                input_packets=ch.unique,depth_counts=dict(Counter(e.roll)),
                rollbacks=len(e.roll),maximum=max(e.roll,default=0),
                mean_depth=round(statistics.mean(e.roll),3) if e.roll else 0,
                lead_estimate_frames=pct(list(ch.metrics['lead_f'])),corrections=corrections,
                checks=checks,wait_frames=len(waiting),wait_ms=round(waittime*1000,2),
                skipped=max(0,e.next-drawn),present_failures=failures,
                audio_empty=empty,audio_errors=errors,write_gaps=sound_misses,
                interval_ms=pct(ticks),local_input_ms=pct(use_times),local_present_ms=pct(present_times),
                desync=result_status=='desync',disconnected=result_status!='completed',reason=result_status)
def session(role,host,port,code,delay,n=SESSION_FRAMES,auto=False,lag=0,ready=None,cfg=None):

    if len(code)!=16 or not 0<=delay<=3 or not 1024<=port<=65535 or not 60<=n<=SESSION_FRAMES:raise ValueError('invalid options')
    host=local(host)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        expected=None
        sock.bind((host,0 if role else port))
        if ready:ready.set()
        cfg=cfg or dict(rtt=2*lag)
        with Worker(auto,cfg.get('mode'),cfg.get('volume'),cfg.get('hold',0),display=cfg.get('probe_display') or cfg.get('view_mode'),hidden=cfg.get('hidden_bot',False)) as w:
            status('接続待ち / Connecting (18 s)')
            key=handshake(sock,(host,port) if role else None,role,code,identity(w),delay,n,expected)
            try:return play(w,sock,key,role,delay,n,auto,lag,cfg)
            finally:
                try:sock.send(tag(key,b'bye'))
                except OSError:pass
def trial(role,port,code,results,event,n):
    try:results.put(session(role,'127.0.0.1',port,code,1,n,True,25,event))
    except BaseException:results.put(None);raise
if __name__=='__main__':
    code=secrets.token_bytes(16);results=mp.Queue();event=mp.Event()
    port=30000+secrets.randbelow(10000)
    n=int(sys.argv[1]) if len(sys.argv)>1 else 300
    peers=[mp.Process(target=trial,args=(r,port,code,results,event,n)) for r in range(2)]
    peers[0].start();event.wait(5);peers[1].start()
    for p in peers:p.join()
    if any(p.exitcode for p in peers):raise RuntimeError('peer exit')
    stats=[results.get(timeout=2) for p in peers]
    if stats[0]['digest']!=stats[1]['digest']:raise ValueError('desync')
    print(stats)
    Path(f'live-{n}.json').write_text(json.dumps(stats,indent=2))
