"""Rewrites the sound and texture parts of CREDITS.md, and data/credits.tres for the menu."""
import json,os,re
R=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'))+'/'
p=R+'CREDITS.md'; t=open(p,encoding='utf8').read().split('\n## Sound effects')[0].rstrip()
s=json.load(open(R+'tools/audio/sound_credits.json',encoding='utf8'))
h={m[0]:m[1] for m in re.findall(r'"(\w+)": \("(\w+)"',open(R+'tools/station/surfaces.py',encoding='utf8').read())}
out=[t,'','## Sound effects and ambience',f'Freesound recordings, by way of the FSD50K dataset (Fonseca et al.), downloaded {s["date"]}. Edited: cut, filtered, levelled and looped.','All may be used commercially.','','| Asset | Creator | Source | Licence | Commercial use | Attribution | Downloaded | Files |','|---|---|---|---|---|---|---|---|']
for r in s['rows']: out.append('| '+' | '.join([r[0],r[1],r[2],r[3],r[4],r[5],s['date'],r[6].replace('assets/audio/','').replace('*','')])+' |')
out+=['','## Textures','Photographs from Poly Haven and ambientCG, CC0 1.0: commercial use allowed, no attribution needed. Resized and toned.','','| Asset | Source | File |','|---|---|---|']
for k,v in h.items(): out.append(f'| {v} | '+(f'https://ambientcg.com/view?id={v}' if v[0].isupper() else f'https://polyhaven.com/a/{v}')+f' | assets/textures/surfaces/{k}.jpg |')
open(p,'w',encoding='utf8',newline='\n').write('\n'.join(out)+'\n')
# menu text
rows=[(m[0],m[1],m[2]) for m in re.findall(r'^\| \[(.+?)\]\(.*?\) \| (.+?) \| (CC.*?) \|',t,re.M)]
by={}
for n,a,l in rows+[(r[0],r[1],r[3]) for r in s['rows']]: by.setdefault(('BY' in l,a),[]).append(n)
def esc(x): return x.replace('\\','\\\\').replace('"','\\"').replace('[','(').replace(']',')')
L=['[b]Night Shift[/b]','','[b]Customer voices[/b]','Volunteer readers from LibriTTS (Zen et al., 2019), taken from LibriVox. CC BY 4.0, creativecommons.org/licenses/by/4.0. Trimmed, levelled and given room sound.','','[b]Motion capture[/b]','The data used in this project was obtained from mocap.cs.cmu.edu.','The database was created with funding from NSF EIA-0196217.','','[b]Sounds, CC BY[/b]','From freesound.org, edited. creativecommons.org/licenses/by/3.0 and by/4.0.']
L+=[f'{a}: '+', '.join(sorted(set(n))) for (b,a),n in sorted(by.items(),key=lambda z:z[0][1].lower()) if b]
L+=['','[b]Sounds, CC0, with thanks[/b]',', '.join(sorted({a for (b,a) in by if not b},key=str.lower)),'','[b]Textures, CC0[/b]','Poly Haven and ambientCG.']
open(R+'data/credits.tres','w',encoding='utf8',newline='\n').write('[gd_resource type="Resource" script_class="CreditsData" format=3]\n\n[ext_resource type="Script" path="res://data/schema/CreditsData.gd" id="data"]\n\n[resource]\nscript = ExtResource("data")\ntext = "'+esc('\n'.join(L)).replace('(b)','[b]').replace('(/b)','[/b]')+'"\n')
print(len(s['rows']),len(rows),len(L))
