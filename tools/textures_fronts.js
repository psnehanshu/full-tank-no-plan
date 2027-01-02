// Shopfronts and wall signs for the streets of the old town, all invented.  usage: node textures_fronts.js <font package dir> <out dir>
// One sheet of 2048 x 1024: 8 x 3 shopfronts of 256 x 256 (4 m wide, 3.6 m high), below them 4 x 4 signs of 512 x 64; see tools/fronts.py
const {chromium}=require('playwright'),fs=require('fs');const [,,F,O]=process.argv;
const f=w=>fs.readFileSync(`${F}/files/noto-sans-bengali-bengali-${w}-normal.woff2`).toString('base64');
const rnd=(s=>()=>(s=(s*16807)%2147483647)/2147483647)(97531);const pick=a=>a[rnd()*a.length|0];const C=['#b5352a','#d98a2b','#e3c04a','#3a8a5c','#2f67a8','#3f9fb5','#7a4c96','#cf6a85','#e6dcc6','#2b3f66','#8a9a45','#5b4636'];
const R=(x,y,w,h,c,e='')=>`<rect x=${x} y=${y} width=${w} height=${h} fill="${c}" ${e} />`;
const sign=(t,bg,fg,e='')=>R(0,0,256,58,bg)+R(0,54,256,5,'#1c1a18')+`<text x=128 y=${e?31:39} text-anchor=middle font-family="B,Arial" font-weight=700 font-size=${e?27:31} fill="${fg}" textLength=${Math.min(232,t.length*17)} lengthAdjust=spacingAndGlyphs>${t}</text>`+(e?`<text x=128 y=50 text-anchor=middle font-family="Arial" font-weight=700 font-size=14 fill="${fg}">${e}</text>`:'');
const shut=(x,w,c,y=60)=>{let s=R(x,y,w,178,c);for(let i=0;i<178;i+=9)s+=R(x,y+i,w,2,'#0004')+R(x,y+i+3,w,2,'#fff2');return s+R(x,y+170,w,8,'#2a2724')+R(x+w/2-7,y+150,14,9,'#1c1a18')};
const open=(g)=>R(8,60,240,178,'#17130f')+R(8,60,240,10,'#4b4238')+g+R(0,58,9,182,'#8f887c')+R(247,58,9,182,'#8f887c');
const shelves=(k,cs)=>{let s='';for(let r=0;r<k;r++){const y=78+r*(112/k);for(let x=14;x<242;){const w=6+rnd()*13,h=(112/k)*(.45+rnd()*.42);s+=R(x,y+112/k-h-3,w,h,pick(cs));x+=w+1.5}s+=R(12,y+112/k-3,232,3,'#8d7a5f')}return s};
const counter=c=>R(20,196,170,42,c)+R(16,190,178,7,'#d8cdb6');
const man=(x,y,c)=>`<circle cx=${x} cy=${y} r=8 fill="#5b3a25"/>`+`<path d="M${x-13} ${y+44}q0 -34 13 -34t13 34z" fill="${c}"/>`;
const hang=(n,y,h,cs)=>{let s=R(10,y-4,236,3,'#777');for(let i=0;i<n;i++){const x=14+i*232/n,w=232/n-3,c=pick(cs);s+=`<path d="M${x} ${y}h${w}l${w*.06} ${h*(.8+rnd()*.2)}h${-w*1.12}z" fill="${c}"/>`+R(x+w*.45,y,2,h*.75,'#0003')}return s};
const glassf=(c,g)=>R(6,60,244,178,'#2c3a42')+`<path d="M6 60h120l-70 178H6z" fill="#ffffff12"/>`+g+[6,86,166,246].map(x=>R(x,60,5,178,c)).join('')+R(6,60,244,5,c);
const dummy=(x,c)=>`<circle cx=${x} cy=112 r=7 fill="#d8c7b2"/><path d="M${x-12} 124h24l6 40l-8 52h-20l-8 -52z" fill="${c}"/>`;
const tyre=(x,y)=>`<circle cx=${x} cy=${y} r=17 fill="#0c0c0d" stroke="#3a3a3c" stroke-width=3 /><circle cx=${x} cy=${y} r=7 fill="#45403a"/>`;
const steps=R(0,238,256,18,'#8b857b')+R(0,246,256,10,'#6f6a62');
const goods=['#c94f38','#e0a63a','#f0e6cf','#4f8f5e','#3f6fa5','#a94f7b','#8c6a45'];
const S=[
 [sign('বৰলুইত বস্ত্ৰালয়','#8e1c4a','#ffe9b8'),open(shelves(5,C)+counter('#6b4a2c')+man(210,150,'#3f6fa5'))],
 [sign('প্ৰগতি ষ্ট’ৰ','#174a92','#ffffff','PRAGATI STORE'),shut(6,120,'#7d8f9c')+shut(130,120,'#7d8f9c')],
 [sign('জোনাকী ফেচন','#1d1d22','#f3d06a','JONAKI FASHION'),glassf('#c9ccd0',dummy(46,'#b5352a')+dummy(126,'#2f67a8')+dummy(206,'#d98a2b'))],
 [sign('নয়ন অপটিকেলছ','#f1ede2','#1c3f8c','NAYAN OPTICALS'),glassf('#e7e3da',R(20,90,60,90,'#dfe8ea')+R(98,90,60,90,'#dfe8ea')+R(178,90,60,90,'#dfe8ea')+[...Array(18)].map((_,i)=>R(26+(i%3)*18+(i/9|0)*78,98+(i%9/3|0)*26,13,7,'#333')).join(''))],
 [sign('মিঠাই ঘৰ','#c8281e','#fff3cf','SWEETS & SNACKS'),open(R(14,76,228,66,'#e9d8a6')+[...Array(27)].map((_,i)=>R(18+i%9*25,82+(i/9|0)*21,20,12,pick(['#c9822b','#f5ead2','#e8a8a0','#8d5a2b']),'rx=5')).join('')+R(12,150,160,88,'#a8c3c9')+R(12,150,160,6,'#e8e2d4')+man(212,140,'#e8e2d4'))],
 [sign('ৰূপালী জুৱেলাৰ্ছ','#3a0d16','#ffd24d'),glassf('#b98b35',R(16,150,70,60,'#7a0f20')+R(94,150,68,60,'#7a0f20')+R(174,150,70,60,'#7a0f20')+[...Array(24)].map((_,i)=>`<circle cx=${24+i%12*19} cy=${164+(i/12|0)*24} r=5 fill="#e9bf4b"/>`).join(''))],
 [sign('অজন্তা ইলেক্ট্ৰিকেলছ','#f4c20d','#1a1a1a'),open([...Array(9)].map((_,i)=>`<circle cx=${30+i*24} cy=${86+i%2*12} r=8 fill="#fff2b8"/>`).join('')+shelves(4,['#f0e6cf','#d8d8d8','#3f6fa5','#c94f38','#222'])+counter('#39424a'))],
 [sign('শ্ৰী টেইলৰ্ছ','#215a3a','#ffffff','SUITS · BLOUSES'),shut(6,160,'#3d6fa8')+R(170,60,80,178,'#3b2c20')+R(176,66,68,172,'#5a4431')+R(232,150,5,14,'#d8b052')],
 [sign('টায়াৰ হাউচ','#e8641b','#111'),open([0,1,2,3].map(r=>[...Array(6)].map((_,i)=>tyre(30+i*38,94+r*36)).join('')).join(''))],
 [sign('নিউ হাৰ্ডৱেৰ','#33373c','#ffd34d','PIPES · PAINTS · TOOLS'),open([...Array(11)].map((_,i)=>R(16+i*9,72,5,166,pick(['#d8d8d0','#8a8f94','#3f6fa5']))).join('')+[...Array(16)].map((_,i)=>R(124+i%4*29,100+(i/4|0)*33,24,27,pick(goods),'rx=3')).join(''))],
 [sign('ফাৰ্মাচী','#0b7a4b','#ffffff','PHARMACY  24 × 7'),open(R(8,70,240,168,'#e7eeec')+[0,1,2,3].map(r=>[...Array(20)].map((_,i)=>R(14+i*11.6,76+r*27,9,21,pick(['#ffffff','#9cc7dd','#e28f7c','#8fc49a','#f0d98c']))).join('')+R(12,98+r*27,232,3,'#9aa8a6')).join('')+R(12,190,232,48,'#4f8f7a')+man(160,150,'#ffffff'))],
 [sign('মোবাইল জ’ন','#5b2a86','#ffffff','RECHARGE · REPAIR'),glassf('#8a8f98',R(14,80,70,120,'#1f6fd0')+R(94,80,68,120,'#e3572b')+R(174,80,70,120,'#151a2e')+[30,60,110,140,190,220].map(x=>R(x-9,104,18,36,'#0a0a0a','rx=3')+R(x-7,108,14,28,'#8fd0f5')).join(''))],
 [sign('চাহ ঘৰ','#2c6b2f','#fff8de','TEA · SAMOSA · PARATHA'),open(R(8,70,240,90,'#3a2a1c')+R(14,172,150,66,'#9a4a2a')+R(10,166,158,8,'#cfc7b8')+`<ellipse cx=52 cy=160 rx=26 ry=14 fill="#8f9296"/><ellipse cx=118 cy=160 rx=22 ry=12 fill="#2b2b2c"/>`+man(206,140,'#a94f7b')+man(86,118,'#d8c7a8')+R(190,188,52,50,'#6b5138'))],
 [sign('গামোচা ভঁড়াল','#f5f1e6','#b3141c','HANDLOOM'),open(hang(13,74,150,['#f5f1e6','#f0ebdd','#b3141c','#e9dfc4','#9c1f2a']))],
 [sign('শিশু কুটিৰ','#1f9fb8','#fffbe0','KIDS WEAR & TOYS'),open(hang(15,74,70,C)+shelves(5,C).replace(/<rect x=1[24] y=(7|8|9)\d/g,'<rect x=-99 y=0'))],
 [sign('বন্ধ · TO LET','#d9d2c2','#7a1d16'),shut(6,244,'#8d5a46')],
 [sign('প্ৰিণ্ট পইণ্ট','#ffffff','#0a62b0','XEROX · PRINT · LAMINATION'),open(R(8,70,240,168,'#cfd6d8')+R(16,150,84,88,'#dfe2e4')+R(16,150,84,10,'#3b4046')+R(120,90,118,70,'#ffffff')+[...Array(12)].map((_,i)=>R(124+i%4*28,94+(i/4|0)*22,24,18,pick(C))).join('')+man(150,166,'#2b3f66')+R(116,206,132,32,'#8a7350'))],
 [sign('পেইণ্ট গেলাৰী','#e23b7a','#ffffff'),open([0,1,2,3,4].map(r=>[...Array(11)].map((_,i)=>R(14+i*21,76+r*32,18,24,pick(['#ffffff','#e7e3da']),'rx=2')+R(14+i*21,84+r*32,18,9,pick(C))).join('')).join(''))],
 [sign('ফল-মূলৰ দোকান','#3b7d2b','#fff6c9'),open([0,1,2].map(r=>`<g transform="translate(0 ${r*40})">`+R(12,112,232,32,['#7a5a34','#6b4c2a','#7a5a34'][r])+[...Array(20)].map((_,i)=>`<circle cx=${20+i*11.4} cy=${108+(i%2)*4} r=7.5 fill="${['#e0872a','#c9302c','#8fae3a','#e3c04a','#6a2f4f'][(i/4+r*2|0)%5]}"/>`).join('')+'</g>').join(''))],
 [sign('কিতাপ ঘৰ','#14315e','#ffe28a','BOOKS · STATIONERY'),open(shelves(7,C))],
 [sign('ডিজিটেল ষ্টুডিঅ’','#111827','#7fd3ff','PHOTO · VIDEO'),glassf('#aab0b6',R(14,76,70,140,'#d9a441')+R(94,76,68,140,'#4f7fb5')+R(174,76,70,140,'#8d5aa0')+[49,128,209].map(x=>`<circle cx=${x} cy=130 r=16 fill="#6b4630"/><path d="M${x-28} 206q0 -54 28 -54t28 54z" fill="#f0e6cf"/>`).join(''))],
 [sign('বেটাৰী চেণ্টাৰ','#0e5a8a','#fff27a'),shut(6,80,'#9c9488')+R(90,60,160,178,'#15110e')+[0,1,2].map(r=>[...Array(5)].map((_,i)=>R(98+i*30,92+r*48,25,30,pick(['#2b3f66','#b5352a','#1c1c1c']))+R(102+i*30,88+r*48,5,5,'#c9c9c9')).join('')+R(94,122+r*48,152,4,'#6b6b6b')).join('')],
 [sign('গৃহশোভা','#7a4320','#ffe9c9','CURTAINS · FURNISHING'),open(hang(9,70,166,['#8c2f3a','#c79a4b','#4c6b5a','#7d6a98','#d9cdb5','#a8552f']))],
 [sign('আশা টেলিকম','#e9ebee','#c8161d','SIM · DATA · BILLS'),shut(6,118,'#5f7f5c')+shut(132,118,'#a8442f')]];
const strips=[['হোটেল জোনাকী · HOTEL JONAKI','#7a0c0c','#ffe14d'],['লুইত লজ · LUIT LODGE','#f4c20d','#14315e'],['DENTAL CLINIC · দন্ত চিকিৎসালয়','#ffffff','#0a62b0'],['COMPUTER CENTRE · কম্পিউটাৰ','#123a78','#ffffff'],
 ['COACHING CLASSES · কোচিং','#e8641b','#ffffff'],['TOURS & TRAVELS · ভ্ৰমণ','#0b7a4b','#ffffff'],['অসম কাৰ্ট’ৰ চ’ৰুম','#5b2a86','#ffe9b8'],['FAMILY RESTAURANT · ভাত ঘৰ','#b3141c','#fff3cf'],
 ['GYM · ব্যায়ামাগাৰ','#15171c','#ff7a3c'],['LAW CHAMBER · উকীল','#ece6d6','#3a2a1c'],['BEAUTY PARLOUR · ৰূপসজ্জা','#d23f83','#ffffff'],['ৰঙালী এম্প’ৰিয়াম','#8e1c1c','#ffd98a'],
 ['BANQUET HALL · বিবাহ ভৱন','#3a0d16','#ffd24d'],['X-RAY · PATHOLOGY','#e9f2f5','#a11d1d'],['FURNITURE MART · আচবাব','#6b3f1d','#ffe9c9'],['MUSIC SCHOOL · সংগীত','#1f9fb8','#ffffff']];
const html=`<div id=x style="width:2048px;height:1024px;position:relative;background:#555">${S.map(([a,b],i)=>`<svg style="position:absolute;left:${i%8*256}px;top:${(i/8|0)*256}px" width=256 height=256>${R(0,0,256,256,'#a79f92')}${b}${a}${steps}<rect width=256 height=256 fill="url(#d)"/><defs><linearGradient id=d x1=0 y1=0 x2=0 y2=1><stop offset=.22 stop-color="#000" stop-opacity=.28 /><stop offset=.45 stop-color="#000" stop-opacity=.02 /><stop offset=1 stop-color="#3a2c1c" stop-opacity=.25 /></linearGradient></defs></svg>`).join('')}
${strips.map(([t,b,c],i)=>`<svg style="position:absolute;left:${i%4*512}px;top:${768+(i/4|0)*64}px" width=512 height=64>${R(0,0,512,64,b)}${R(4,4,504,56,'none',`stroke="${c}" stroke-width=2 stroke-opacity=.5`)}<text x=256 y=45 text-anchor=middle font-family="B,Arial" font-weight=700 font-size=38 fill="${c}" textLength=${Math.min(484,t.length*19)} lengthAdjust=spacingAndGlyphs>${t}</text></svg>`).join('')}</div>`;
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:2100,height:1100}});await p.setContent(`<style>@font-face{font-family:B;src:url(data:font/woff2;base64,${f(700)})}body{margin:0}</style>${html}`);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(200);await (await p.$('#x')).screenshot({path:`${O}/fronts.png`});await b.close()})();
