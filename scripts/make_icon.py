from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
im=Image.new('RGBA',(256,256),(0,0,0,0));d=ImageDraw.Draw(im)
d.rounded_rectangle((12,12,244,244),radius=48,fill='#102635')
d.rounded_rectangle((39,85,217,174),radius=36,fill='#208E78')
d.ellipse((42,126,104,194),fill='#208E78');d.ellipse((152,126,214,194),fill='#208E78')
d.rounded_rectangle((63,107,78,148),4,fill='#EDF7F4');d.rounded_rectangle((50,120,91,135),4,fill='#EDF7F4')
for x,y in [(181,104),(194,117),(181,130),(168,117)]:d.ellipse((x-6,y-6,x+6,y+6),fill='#EDF7F4')
d.ellipse((110,153,126,169),fill='#102635');d.ellipse((130,153,146,169),fill='#102635')
im.save(root/'installer'/'dragonrise.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
