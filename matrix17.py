import os,sys,net,games
if __name__=='__main__':
 for g in sys.argv[1:] or games.GAMES:
    print("TEST",g,flush=True)
    os.environ['RB_GAME']=g
    try:net.run([(50,0,0,0,2800 if g in list(games.GAMES)[:6] else 1200)],'scratch/'+g+'.jsonl')
    except Exception as e: print("FAIL",g,e,flush=True)
