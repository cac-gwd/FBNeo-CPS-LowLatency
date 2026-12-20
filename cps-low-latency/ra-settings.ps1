param([string]$Path,[string]$Roms,[switch]$SyncOnly)
$ErrorActionPreference='Stop'
$games=@(Import-Csv "$PSScriptRoot/ra-games.csv" -Encoding UTF8)
$versions=@{}
foreach($v in Import-Csv "$PSScriptRoot/ra-versions.csv" -Encoding UTF8){$versions[$v.Id]=$v}
$english=[Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName -ne 'ja'
function T($ja,$en){if($script:english){return $en};return $ja}
$verified=@{}
$custom=@{}
$section=''
$globalDepth=0
$invalid=$false
$seen=@{}
if(Test-Path -LiteralPath $Path){
 foreach($line in Get-Content -LiteralPath $Path){
  if($line -match '^\s*([;#].*)?$'){continue}
  if($line -match '^\s*\[(ui|global|recommended|game)\]\s*$'){
   $section=$Matches[1]
   if($seen.ContainsKey($section)){$invalid=$true}
   $seen[$section]=$true
   continue
  }
  if(!$section -or $line -notmatch '^\s*([a-zA-Z0-9_-]+)\s*=\s*([a-zA-Z0-9]+)\s*$'){$invalid=$true;continue}
  $key=$Matches[1];$v=$Matches[2]
  if($seen.ContainsKey("$section/$key")){$invalid=$true}
  $seen["$section/$key"]=$true
  if($section -eq 'ui' -and $key -eq 'language' -and $v -in 'en','ja'){$english=$v -eq 'en'}
  elseif($section -eq 'global' -and $key -eq 'depth' -and $v -match '^[012]$'){$globalDepth=[int]$v}
  elseif($section -in 'game','recommended' -and $v -match '^[012]$'){
   if($section -eq 'game'){$custom[$key]=[int]$v}
  }else{$invalid=$true}
 }
 if(!$seen.ContainsKey('global/depth') -or !$seen.ContainsKey('game')){$invalid=$true}
 if($invalid){$globalDepth=0;$custom.Clear()}
}
foreach($g in $games){
 if($verified.ContainsKey($g.Id) -or $g.Depth -notmatch '^[012]$'){throw (T "登録データエラー $($g.Id)" "Invalid recommendation $($g.Id)")}
 $verified[$g.Id]=$g
}
function Save-Profile {
 $lines=@('[ui]',('language='+(T 'ja' 'en')),'[global]',"depth=$script:globalDepth",'[recommended]')
 foreach($game in $games){$lines+="$($game.Id)=$($game.Depth)"}
 $lines+='[game]'
 foreach($key in ($custom.Keys|Sort-Object)){$lines+="$key=$($custom[$key])"}
 $temp=$Path+'.'+[guid]::NewGuid().ToString('N')
 [IO.File]::WriteAllLines($temp,[string[]]$lines,[Text.Encoding]::ASCII)
 if([IO.File]::Exists($Path)){
  $backup=if($script:invalid){$Path+'.damaged-'+[guid]::NewGuid().ToString('N')}else{$Path+'.previous'}
  [IO.File]::Replace($temp,$Path,$backup)
  $script:invalid=$false
 }
 else{[IO.File]::Move($temp,$Path)}
}
if($SyncOnly){
 $env:FBNEO_RA_LANG=T 'ja' 'en'
 Save-Profile
 return
}
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$form=New-Object Windows.Forms.Form
$form.Text='FBNeo    |    ランアヘッド設定'
$form.Font=New-Object Drawing.Font('Yu Gothic UI',10)
$form.StartPosition='CenterScreen'
$form.BackColor=[Drawing.Color]::FromArgb(245,247,250)
$form.AutoScaleMode='None'
$form.AutoScroll=$true
$graphics=$form.CreateGraphics()
$scale=$graphics.DpiX/96
$graphics.Dispose()
function Px($n){return [int]($n*$scale)}
$form.ClientSize=New-Object Drawing.Size((Px 1100),(Px 684))
$form.MinimumSize=New-Object Drawing.Size((Px 1050),(Px 530))
$form.MaximumSize=[Windows.Forms.Screen]::PrimaryScreen.WorkingArea.Size
function ControlAt($type,$title,$x,$y,$w,$h,$anchor='Top,Left'){
 $c=New-Object ("Windows.Forms."+$type)
 $c.Text=$title
 $c.SetBounds((Px $x),(Px $y),(Px $w),(Px $h))
 $c.Anchor=$anchor
 if($type -eq 'ComboBox'){$c.DropDownStyle='DropDownList'}
 $form.Controls.Add($c)
 return $c
}
$searchLabel=ControlAt Label '' 18 20 148 28
$query=ControlAt TextBox '' 167 16 251 32
$board=ControlAt ComboBox '' 430 16 128 32
$defaultLabel=ControlAt Label '' 574 20 276 30 'Top,Right'
$defaultLabel.TextAlign='TopRight'
$default=ControlAt ComboBox '' 860 16 74 32 'Top,Right'
$lang=ControlAt ComboBox '' 947 16 131 32 'Top,Right'
$lang.Items.AddRange(@('日本語','English'))
$lang.SelectedIndex=[int]$english
$default.Items.AddRange(@('0F','1F','2F'))
$default.SelectedIndex=$globalDepth
$list=ControlAt ListView '' 18 56 1060 416 'Top,Bottom,Left,Right'
$list.View='Details'
$list.FullRowSelect=$true
$list.HideSelection=$false
$list.MultiSelect=$false
$list.GridLines=$true
$list.ShowItemToolTips=$true
$fields='Title','Id','Board','Revision','Rec','Choice','State'
$widths=364,93,66,170,103,153,90
for($i=0;$i -lt $fields.Count;$i++){$null=$list.Columns.Add(' ',(Px $widths[$i]))}
$summary=ControlAt Label '' 20 483 1055 31 'Left,Bottom,Right'
$summary.ForeColor=[Drawing.Color]::FromArgb(10,69,117)
$reason=ControlAt Label '' 20 514 1055 48 'Left,Bottom,Right'
$choice=ControlAt ComboBox '' 18 565 290 36 'Left,Bottom'
$reset=ControlAt Button '' 320 561 209 36 'Left,Bottom'
$resetAll=ControlAt Button '' 540 561 240 36 'Left,Bottom'
$info=ControlAt Label '' 20 617 553 56 'Left,Bottom'
$save=ControlAt Button '' 633 617 120 44 'Right,Bottom'
$go=ControlAt Button '' 769 617 309 44 'Right,Bottom'
function Set-Labels {
 $state.busy=$true
 $form.Text=T 'FBNeo    |    ランアヘッド設定' 'FBNeo    |    Run-ahead settings'
 $searchLabel.Text=T 'ゲーム名・ROM検索' 'Title or ROM'
 $index=[Math]::Max(0,$board.SelectedIndex)
 $board.Items.Clear()
 $board.Items.AddRange(@((T '全基板' 'All boards'),'CPS1','CPS2','CPS3',(T 'その他' 'Other')))
 $board.SelectedIndex=$index
 $defaultLabel.Text=T '未検証のCPS2用の既定値' 'Default for unverified CPS2 games'
 $headers=if($script:english){'Game title','ROM','Board','Region / version','Recommended','Setting','Status'}else{'ゲームタイトル','ROM','基板','地域・バージョン','推奨','設定','検証状況'}
 for($i=0;$i -lt $fields.Count;$i++){$list.Columns[$i].Text=$headers[$i]}
 $choice.Items.Clear()
 $choice.Items.AddRange(@((T '推奨' 'Recommended'),(T '0F（無効）' '0F (Off)'),'1F','2F'))
 $reset.Text=T '選択を推奨に戻す' 'Use recommended'
 $resetAll.Text=T 'すべて推奨に戻す…' 'Restore all recommendations…'
 $save.Text=T '保存' 'Save'
 $go.Text=T '保存して起動  (Enter)' 'Save and launch  (Enter)'
 $state.busy=$false
}
$go.BackColor=[Drawing.Color]::FromArgb(14,89,148)
$go.ForeColor=[Drawing.Color]::White
$go.FlatStyle='Flat'
$form.AcceptButton=$go
$entries=@($games)
if(!(Test-Path -LiteralPath $Roms -PathType Container)){[void][IO.Directory]::CreateDirectory($Roms)}
foreach($name in (@(Get-ChildItem $Roms -File | Where-Object Extension -in '.zip','.7z' | ForEach-Object BaseName)+@($custom.Keys)|Sort-Object -Unique)){
 if($verified.ContainsKey($name) -or $name -notmatch '^[a-zA-Z0-9_-]+$'){continue}
 $v=$versions[$name]
 if(!$v){continue}
 $chip=if($v){$v.Board}else{'Other'}
 $entries+=[pscustomobject]@{Id=$name;Title=$name;Board=$chip}
}
$sortKey=''
$descending=$false
$state=@{busy=$false;id='hsf2j'}
function RowFor($entry){
 $id=$entry.Id
 $known=$verified.ContainsKey($id)
 $manual=$custom.ContainsKey($id)
 $rec=if($known){"$($entry.Depth)F"}else{'－'}
 $v=$versions[$id]
 $title=if($known -and !$script:english){$entry.Title}elseif($v){$v.TitleEN}else{$id}
 $region=if($v){$v.Version}else{'—'}
 if(!$script:english){$region=$region -replace '^Japan','日本' -replace '^World','世界' -replace '^Europe','欧州' -replace '^Asia','アジア' -replace '^USA','米国'}
 $value=if(!$known -and $entry.Board -ne 'CPS2'){'N/A'}elseif($manual){"$($custom[$id])F"}elseif($known){$rec}else{"$($default.SelectedIndex)F"}
 $setting=if($value -eq 'N/A'){T '対象外' 'N/A'}elseif($manual){$value}elseif($known){T "推奨 ($value)" "Recommended ($value)"}else{T "既定 ($value)" "Default ($value)"}
 $label=if(!$known){T '未検証' 'Unverified'}else{T '検証済み' 'Verified'}
 $why=if($known){T $entry.Reason $entry.ReasonEN}elseif($v){T 'このバージョンの推奨値はまだありません。' 'No recommendation for this version yet.'}else{T 'ROM名を識別できません。本体の一覧から選択してください。' 'Unknown ROM identifier. Select the game in the FBNeo browser.'}
 $chip=if($entry.Board -eq 'Other'){T 'その他' 'Other'}else{$entry.Board}
 [pscustomobject]@{Title=$title;Id=$id;Board=$chip;Revision=$region;Rec=$rec;Choice=$setting;Value=$value;State=$label;Reason=$why;Known=$known;Diff=($known -and $rec -ne $value)}
}
function Show-Details {
 if($state.busy){return}
 $has=$list.SelectedItems.Count -gt 0
 foreach($c in $choice,$go,$reset){$c.Enabled=$has}
 if(!$has){$summary.Text=T '該当するゲームがありません' 'No matching games';$reason.Text='';return}
 $r=$list.SelectedItems[0].Tag
 $state.id=$r.Id
 $state.busy=$true
 $choice.Enabled=($r.Value -ne 'N/A')
 $reset.Enabled=$choice.Enabled
 $choice.Items[0]=if($r.Known){T '推奨' 'Recommended'}else{T '既定' 'Default'}
 $reset.Text=if($r.Known){T '選択を推奨に戻す' 'Use recommended'}else{T '選択を既定に戻す' 'Use default'}
 $choice.SelectedIndex=if($custom.ContainsKey($r.Id)){1+$custom[$r.Id]}else{0}
 $state.busy=$false
 $summary.Text="$($r.Title)   [$($r.Id)]    $($r.Revision)"
 if($r.Diff){$summary.Text+=T '    ※ 推奨と異なる設定' '    • Different from recommendation'}
 $reason.Text=$r.Reason
 $info.Text=T '変更は「保存」または「保存して起動」で反映します。' 'Choose Save or Save and launch to keep your changes.'
 if($script:invalid){$info.Text=T '設定ファイルに異常があります。保存時に元のファイルを退避します。' 'Invalid settings. Saving will keep a separate copy of the damaged file.'}
}
function Refresh-Games {
 $state.busy=$true
 $list.BeginUpdate()
 $list.Items.Clear()
 $term=$query.Text.Trim().Normalize([Text.NormalizationForm]::FormKC)
 $rows=foreach($entry in $entries){
  if($board.SelectedIndex -gt 0 -and $entry.Board -ne @('','CPS1','CPS2','CPS3','Other')[$board.SelectedIndex]){continue}
  $row=RowFor $entry
  if("$($row.Title) $($row.Revision) $($versions[$entry.Id].TitleEN) $($entry.Title) $($entry.Id) $($entry.Revision)".Normalize([Text.NormalizationForm]::FormKC).IndexOf($term,[StringComparison]::OrdinalIgnoreCase) -lt 0){continue}
  $row
 }
 if($script:sortKey){$rows=$rows|Sort-Object $script:sortKey -Descending:$script:descending}
 $index=0
 foreach($r in $rows){
  $item=$list.Items.Add($r.Title)
  foreach($key in $fields[1..6]){$null=$item.SubItems.Add([string]$r.$key)}
  $item.Tag=$r
  $item.ToolTipText=$r.Title+'   '+$r.Revision+'   '+$r.Reason
  if(!$r.Known){$item.ForeColor=[Drawing.Color]::DimGray}
  if($r.Diff){$item.BackColor=[Drawing.Color]::LemonChiffon}
  if($state.id -eq $r.Id){$index=$item.Index}
 }
 $list.EndUpdate()
 if($list.Items.Count){$list.Items[$index].Selected=$true;$list.Items[$index].EnsureVisible()}
 $state.busy=$false
 Show-Details
}
Set-Labels
$lang.add_SelectedIndexChanged({
 $script:english=$lang.SelectedIndex -eq 1
 Set-Labels
 Refresh-Games
})
$list.add_SelectedIndexChanged({Show-Details})
function Sort-Column([int]$column){
 $key=$fields[$column]
 $script:descending=($key -eq $script:sortKey -and !$script:descending)
 $script:sortKey=$key
 Refresh-Games
}
$list.add_ColumnClick({Sort-Column $_.Column})
$query.add_TextChanged({Refresh-Games})
$board.add_SelectedIndexChanged({if(!$state.busy){Refresh-Games}})
$default.add_SelectedIndexChanged({$script:globalDepth=$default.SelectedIndex;Refresh-Games})
$choice.add_SelectedIndexChanged({
 if($state.busy){return}
 if($choice.SelectedIndex -gt 0){$custom[$state.id]=$choice.SelectedIndex-1}
 else{$custom.Remove($state.id)}
 Refresh-Games
})
$reset.add_Click({$choice.SelectedIndex=0})
function Reset-AllProfiles {
 $custom.Clear()
 $default.SelectedIndex=0
 Refresh-Games
}
$resetAll.add_Click({
 if([Windows.Forms.MessageBox]::Show((T '全ゲームの個別指定を解除し、未検証のCPS2用の既定値を0Fに戻して保存しますか？' 'Clear all overrides, reset the default for unverified CPS2 games to 0F and save?'),(T '推奨設定に戻す' 'Restore recommendations'),'YesNo','Question','Button2') -eq 'Yes'){
  Reset-AllProfiles
  Save-Profile
  $info.Text=T '全設定を推奨値に戻しました。' 'Recommendations restored.'
 }
})
$save.add_Click({Save-Profile;$info.Text=T '保存しました。' 'Saved.'})
$go.add_Click({Save-Profile;$form.DialogResult='OK'})
$form.KeyPreview=$true
$form.add_KeyDown({
 if($_.Control -and $_.KeyCode -eq 'F'){$query.Focus();$query.SelectAll();$_.SuppressKeyPress=$true}
 if($_.KeyCode -eq 'Escape'){$form.Close()}
})
$list.add_DoubleClick({if($go.Enabled){$go.PerformClick()}})
$form.add_Shown({
 Refresh-Games

})
try {
 $result=$form.ShowDialog()
 
 if($result -ne 'OK'){return $false}
 $env:FBNEO_RA_LANG=T 'ja' 'en'
 if($versions.ContainsKey($state.id)){return $state.id}
 return $true
}finally{$form.Dispose()}

