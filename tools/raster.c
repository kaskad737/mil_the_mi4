/* z-buffer rasteriser: used to bake textures and to draw previews without the game */
#include <math.h>
/* v: n*3 corners * (x,y,depth); smaller depth wins (depth = 1/z negated for perspective) */
void raster(int n,const float*v,int W,int H,float*zb,int*id,float*b0,float*b1){
 for(int t=0;t<n;t++){const float*a=v+t*9,*b=a+3,*c=a+6;
  float ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]); if(fabsf(ar)<1e-9f)continue;
  int x0=floorf(fminf(a[0],fminf(b[0],c[0]))),x1=ceilf(fmaxf(a[0],fmaxf(b[0],c[0])));
  int y0=floorf(fminf(a[1],fminf(b[1],c[1]))),y1=ceilf(fmaxf(a[1],fmaxf(b[1],c[1])));
  if(x0<0)x0=0;if(y0<0)y0=0;if(x1>W)x1=W;if(y1>H)y1=H;
  for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){float px=x+.5f,py=y+.5f;
   float w0=((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/ar,w1=((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/ar,w2=1-w0-w1;
   if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;
   float z=w0*a[2]+w1*b[2]+w2*c[2];int k=y*W+x;
   if(z<zb[k]){zb[k]=z;id[k]=t;b0[k]=w0;b1[k]=w1;}}}}
