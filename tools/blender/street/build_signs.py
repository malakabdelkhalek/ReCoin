# The signs of the street, as pictures. Run it in this folder.
from playwright.sync_api import sync_playwright
C="<style>@font-face{font-family:A;src:url(../../../frontend/node_modules/@fontsource-variable/archivo/files/archivo-latin-wght-normal.woff2);font-weight:100 900}@font-face{font-family:R;src:url(../../../frontend/node_modules/@fontsource-variable/readex-pro/files/readex-pro-arabic-wght-normal.woff2);font-weight:160 700;unicode-range:U+0600-06FF,U+FB50-FEFC}body{margin:0;font-family:R,A;font-weight:700;display:flex;align-items:center;justify-content:center;gap:%s;height:100vh;background:%s;color:%s;font-size:%s;line-height:1}</style><body>%s"
S={'cafe':(1400,240,'70px','#7c1f1a','#fff4dc','120px','<span dir=rtl>قهوة الحومة</span><span style="font-size:84px;font-weight:600">Café El Houma</span>'),
'drop':(1400,240,'70px','#123f86','#fff','100px','<span style="font-size:130px;letter-spacing:-.04em">ReCoin</span><span dir=rtl>نقطة تجميع</span>'),
'kg':(360,150,'0','#0c130e','#5dff9a','92px','12.4 kg'),
'truck':(700,240,'0','#f4f4f1','#123f86','150px','<span style="letter-spacing:-.04em">ReCoin</span>'),
'menu':(300,420,'0','#1d211f','#f3eee2','44px','<div dir=rtl style="text-align:center;line-height:1.7">قهوة<br>كابوسان<br>تاي بالنعناع<br><b style="color:#f0b73a">50 كوينز</b></div>')}
import os
with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    for k,(w,h,g,bg,c,f,t) in S.items():
        open('s.html','w').write('<meta charset=utf-8>'+C%(g,bg,c,f,t)); q=b.new_page(viewport=dict(width=w,height=h)); q.goto('file://'+os.getcwd()+'/s.html'); q.wait_for_timeout(300); q.screenshot(path=k+'.png')
