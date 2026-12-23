"""Separate photographed clouds from the sky so the page can relight them. usage: make_clouds.py <raw> <out>"""
import cv2,sys,numpy as np
raw,out=sys.argv[1:3]
h=cv2.imread(f'{raw}/hdri/kloofendal_48d_partly_cloudy_puresky.hdr',-1)[...,::-1].astype(np.float32)
H=h.shape[0]//2; im=h[:H]; L=im.mean(2); rb=im[...,0]/(im[...,2]+1e-4)
# clear sky gets whiter towards the horizon and the sun: compare against a blurred local minimum
base=cv2.erode(cv2.resize(rb,(512,128)),np.ones((13,25))); base=cv2.resize(cv2.GaussianBlur(base,(0,0),9),(im.shape[1],H))
a=np.clip((rb-base-.07)/.34,0,1); a=a*a*(3-2*a); g=np.clip(L/1.55,0,1)**.8
sun=cv2.GaussianBlur((L>6).astype(np.float32),(0,0),14); a*=1-np.clip(sun*2.2,0,1)
cv2.imwrite(f'{out}/clouds.png',(np.dstack([np.zeros_like(a),g,a])*255).astype(np.uint8))   # red: opacity, green: brightness
