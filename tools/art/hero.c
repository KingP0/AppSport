// Personnages originaux d'AppSport : sculpture par champs de distance + rendu manga (cel shading).
// gcc -O3 -march=native -ffast-math -fopenmp hero.c -o hero -lm ; ./hero <kind> <rank> <W> <H> <ss> out.rgba
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float x,y,z;}V; typedef struct{float d;int m;}S;
static inline V v(float x,float y,float z){V a={x,y,z};return a;}
static inline V add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);} static inline V sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
static inline V mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
static inline float len(V a){return sqrtf(dot(a,a));} static inline V nrm(V a){return mul(a,1.f/(len(a)+1e-9f));}
static inline float cl(float x,float a,float b){return x<a?a:x>b?b:x;} static inline float mn(float a,float b){return a<b?a:b;} static inline float mx(float a,float b){return a>b?a:b;}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
static inline float smin(float a,float b,float k){float h=k-fabsf(a-b);if(h<0)h=0;return mn(a,b)-h*h*.25f/k;}
static inline float smax(float a,float b,float k){return -smin(-a,-b,k);}
typedef struct{V x,y,z,o;}F; // repère
static inline V loc(F*f,V p){V q=sub(p,f->o);return v(dot(q,f->x),dot(q,f->y),dot(q,f->z));}
static inline V wor(F*f,V q){return add(f->o,add(mul(f->x,q.x),add(mul(f->y,q.y),mul(f->z,q.z))));}
static F frame(V o,float ry,float rx,float rz){float cy=cosf(ry),sy=sinf(ry),cx=cosf(rx),sx=sinf(rx),cz=cosf(rz),sz=sinf(rz);
 V a[3]={{1,0,0},{0,1,0},{0,0,1}};for(int i=0;i<3;i++){V p=a[i];V q=v(p.x*cz-p.y*sz,p.x*sz+p.y*cz,p.z);p=q;q=v(p.x,p.y*cx-p.z*sx,p.y*sx+p.z*cx);p=q;q=v(p.x*cy+p.z*sy,p.y,-p.x*sy+p.z*cy);a[i]=q;}
 F f={a[0],a[1],a[2],o};return f;}
static inline float ell(V p,V c,V r){V q=sub(p,c);V a=v(q.x/r.x,q.y/r.y,q.z/r.z),b=v(a.x/r.x,a.y/r.y,a.z/r.z);float k=len(a),g=len(b);return k<1e-4f?-mn(r.x,mn(r.y,r.z)):k*(k-1)/g;}
static inline float cone(V p,V a,V b,float ra,float rb){V pa=sub(p,a),ba=sub(b,a);float t=cl(dot(pa,ba)/dot(ba,ba),0,1);return len(sub(pa,mul(ba,t)))-mixf(ra,rb,t);}
// fuseau : muscle renflé (pic en position c)
static inline float spin(V p,V a,V b,float r0,float r,float c){V pa=sub(p,a),ba=sub(b,a);float t=cl(dot(pa,ba)/dot(ba,ba),0,1);float u=t<c?t/c:(1-t)/(1-c);u=u*(2-u);return (len(sub(pa,mul(ba,t)))-(r0+(r-r0)*u));}
static inline float box(V p,V b,float r){V q=v(fabsf(p.x)-b.x+r,fabsf(p.y)-b.y+r,fabsf(p.z)-b.z+r);V m=v(mx(q.x,0),mx(q.y,0),mx(q.z,0));return len(m)+mn(mx(q.x,mx(q.y,q.z)),0)-r;}

typedef struct{V sh,el,wr,hd;V df,ds;V fz;}Arm; typedef struct{V hp,kn,an;V f,s;V toe;}Leg;
static F CH,HE,PE; static Arm A[2]; static Leg L[2]; static float M,FEM,SW,HW; static int KIND,R; static float FLOAT0=0;
static V HA[80],HB[80];static float HR[80];static int NH=0;
static int cape,top,wrap,paul,tattoo,horn,claw,stone; static V COLS[12]; static V RIM; static V HC;static float HRR;
static void setarm(int i,V sh,V e,V w){float s=i?1:-1;(void)s;Arm*a=&A[i];a->sh=sh;a->el=add(sh,mul(nrm(e),.295f));a->wr=add(a->el,mul(nrm(w),.262f));V d=nrm(e),wd=nrm(w);a->hd=add(a->wr,mul(wd,.052f));
 V f=sub(wd,mul(d,dot(wd,d)));if(len(f)<.12f){f=v(0,0,1);f=sub(f,mul(d,dot(f,d)));}a->df=nrm(f);a->ds=nrm(cross(d,a->df));a->fz=nrm(cross(wd,a->ds));}
static void setleg(int i,V hp,V k,V a_,V toe){Leg*l=&L[i];l->hp=hp;l->kn=add(hp,mul(nrm(k),.455f));l->an=add(l->kn,mul(nrm(a_),.435f));V d=nrm(k);V f=nrm(toe);f=nrm(sub(f,mul(d,dot(f,d))));l->f=f;l->s=nrm(cross(d,f));l->toe=nrm(toe);}

static float fold(V p,float a){return a*(sinf(p.y*46+p.x*31+sinf(p.z*25)*2)*sinf(p.x*22-p.y*14+p.z*30));}
static float torso(V p){V q=loc(&CH,p);float ax=fabsf(q.x);V s=v(ax,q.y,q.z);float m=M;
 float rib=ell(s,v(0,.01f,-.012f),v(.142f+.034f*m-.018f*FEM,.205f,.105f+.022f*m));
 V w=loc(&PE,p);V ws=v(fabsf(w.x),w.y,w.z);
 float wa=ell(ws,v(0,.16f,-.004f),v(.108f+.018f*m-.012f*FEM,.19f,.078f+.012f*m));
 float d=smin(rib,wa,.07f);
 float pel=ell(ws,v(0,.01f,-.012f),v(.142f+.012f*m+.018f*FEM,.115f,.098f));
 d=smin(d,pel,.06f);
 // grands dorsaux
 float lat=spin(s,v(.05f,-.16f,-.045f),v(SW-.018f,.10f,-.045f),.02f,.034f+.058f*m-.01f*FEM,.68f);d=smin(d,lat,.03f);
 // trapèzes
 float tr=spin(s,v(.028f,.275f,-.022f),v(SW-.01f,.158f,-.012f),.030f,.030f+.042f*m-.008f*FEM,.42f);d=smin(d,tr,.03f);
 // clavicule
 d=smin(d,cone(s,v(.02f,.158f,.066f),v(SW-.03f,.172f,.03f),.012f,.012f),.02f);
 // pectoraux
 float t=.008f+.050f*m;V pc=sub(s,v(.076f+.014f*m,.062f,.076f+.012f*m));float cr=cosf(.32f),sr=sinf(.32f);V pr=v(pc.x*cr+pc.y*sr,-pc.x*sr+pc.y*cr,pc.z);
 float pec=ell(pr,v(0,0,0),v(.082f+.020f*m,.062f+.010f*m,.026f+t));
 d=smin(d,pec,.010f+.012f*(1-m));
 if(FEM>.5f)d=smin(d,ell(s,v(.07f,.028f,.092f),v(.058f,.055f,.052f)),.018f);
 // abdominaux
 float ab=1e3;for(int i=0;i<4;i++){float y=-.052f-.058f*i;float z=.096f-.012f*i+.016f*m-.006f*FEM;V c=v(.030f+.003f*m-.003f*i*.5f,y,z);ab=mn(ab,ell(s,c,v(.029f+.004f*m,.028f+(i==3)*.018f,.006f+.021f*m)));}
 d=smin(d,ab,.010f+.034f*(1-m));
 // obliques + dentelés
 if(!top)for(int i=0;i<3;i++)d=smin(d,spin(s,v(.128f+.026f*m,-.005f-.036f*i,.045f),v(.098f+.018f*m,-.040f-.036f*i,.082f),.004f,.008f+.007f*m,.5f),.016f);
 d=smin(d,spin(ws,v(.112f+.012f*m,.19f,.030f),v(.098f,.055f,.052f),.02f,.030f+.014f*m,.5f),.022f);
 return d;}
static float armd(V p,Arm*a){float m=M,g=1-.18f*FEM;V d=nrm(sub(a->el,a->sh));
 float r=cone(p,a->sh,a->el,.036f*g+.010f*m,.031f*g+.006f*m);
 V up=mul(a->df,1);
 r=smin(r,spin(p,add(add(a->sh,mul(d,.07f)),mul(up,.016f)),add(a->el,mul(up,.012f)),.018f,g*(.031f+.050f*m),.52f),.016f);
 r=smin(r,spin(p,add(add(a->sh,mul(d,.04f)),mul(up,-.020f)),add(add(a->el,mul(d,-.03f)),mul(up,-.012f)),.018f,g*(.031f+.052f*m),.42f),.014f);
 // deltoïde trois faisceaux
 V o=nrm(sub(a->sh,CH.o));V ou=nrm(add(o,v(0,.55f,0)));
 for(int i=-1;i<2;i++){V c=add(a->sh,add(mul(ou,.012f+.010f*m),mul(CH.z,i*(.024f+.010f*m))));V e=add(a->sh,add(mul(d,.135f),mul(CH.z,i*.006f)));r=smin(r,spin(p,c,e,.020f,g*(.038f+.046f*m),.28f),.010f);}
 // avant-bras
 V w=nrm(sub(a->wr,a->el));r=smin(r,cone(p,a->el,a->wr,.034f*g+.008f*m,.024f*g+.004f*m),.02f);
 r=smin(r,spin(p,add(a->el,add(mul(w,-.03f),mul(a->ds,.012f))),add(a->el,add(mul(w,.20f),mul(a->ds,.006f))),.014f,g*(.031f+.034f*m),.38f),.012f);
 r=smin(r,spin(p,add(a->el,add(mul(w,-.005f),mul(a->ds,-.014f))),add(a->el,add(mul(w,.19f),mul(a->ds,-.004f))),.014f,g*(.028f+.030f*m),.36f),.012f);
 return r;}
static float hand(V p,Arm*a){V w=nrm(sub(a->wr,a->el));V q=sub(p,a->hd);V l=v(dot(q,a->ds),dot(q,w),dot(q,a->fz));float s=1.f+.16f*M-.08f*FEM;
 l=mul(l,1/s);float d=box(l,v(.036f,.034f,.022f),.014f);
 for(int i=0;i<4;i++){float x=-.027f+.018f*i;d=smin(d,cone(l,v(x,.032f,-.006f),v(x,.026f,.030f),.0115f,.0115f),.004f);d=smin(d,cone(l,v(x,.026f,.030f),v(x,-.002f,.030f),.011f,.010f),.004f);}
 d=smin(d,cone(l,v(-.034f,-.012f,.012f),v(-.012f,.012f,.044f),.0125f,.011f),.004f);
 if(claw)for(int i=0;i<4;i++){float x=-.030f+.020f*i;d=smin(d,cone(l,v(x,.034f,.0f),v(x*2.6f,.095f-.4f*fabsf(x),.03f+.02f*(i&1)),.013f,.001f),.006f);}
 d=smin(d,cone(l,v(0,-.055f,0),v(0,-.02f,0),.026f,.028f),.02f);return d*s;}
static float legd(V p,Leg*l,float inf){float m=M;V d=nrm(sub(l->kn,l->hp));float g=1+.05f*FEM;
 float r=cone(p,l->hp,l->kn,.078f*g+.012f*m,.046f);
 r=smin(r,spin(p,add(l->hp,mul(l->f,.028f)),add(l->kn,add(mul(d,-.03f),mul(l->f,.022f))),.03f,.054f+.044f*m,.45f),.018f);
 for(int s=-1;s<2;s+=2){r=smin(r,spin(p,add(l->hp,add(mul(d,.08f),mul(l->s,s*.040f))),add(l->kn,add(mul(d,-.015f),add(mul(l->s,s*.026f),mul(l->f,.014f)))),.024f,.040f+.042f*m,.62f),.016f);}
 r=smin(r,spin(p,add(l->hp,mul(l->f,-.045f)),add(l->kn,mul(l->f,-.022f)),.03f,.050f+.022f*m,.45f),.02f);
 r=smin(r,ell(sub(p,add(l->hp,mul(l->f,-.05f))),v(0,.0f,0),v(.085f,.09f,.075f+.015f*m)),.03f);
 r=smin(r,ell(p,add(l->kn,mul(l->f,.022f)),v(.036f,.042f,.034f)),.02f);
 r=smin(r,cone(p,l->kn,l->an,.044f,.032f),.03f);V c=nrm(sub(l->an,l->kn));
 r=smin(r,spin(p,add(l->kn,mul(l->f,-.022f)),add(l->kn,add(mul(c,.27f),mul(l->f,-.012f))),.02f,.044f+.022f*m,.38f),.02f);
 return r-inf;}
static float boot(V p,Leg*l){V c=nrm(sub(l->an,l->kn));V b=add(l->kn,mul(c,.27f));float r=cone(p,b,l->an,.060f+.010f*M,.047f);
 V h=add(l->an,mul(c,.035f));r=smin(r,cone(p,add(h,mul(l->toe,-.03f)),add(add(h,mul(l->toe,.125f)),mul(c,.012f)),.044f,.036f),.03f);
 r=mn(r,fabsf(cone(p,b,add(b,mul(c,.03f)),.066f+.010f*M,.066f+.010f*M))-.006f);return r;}
static float head(V p,V*lq){V q=loc(&HE,p);*lq=q;V s=v(fabsf(q.x),q.y,q.z);
 float d=ell(s,v(0,.028f,-.012f),v(.076f,.098f,.094f));
 float jw=(FEM>.5f?.040f:.048f+.006f*M);
 d=smin(d,box(sub(s,v(0,-.052f,.030f)),v(jw,.040f,.050f),.024f),.05f);
 d=smin(d,ell(s,v(0,-.094f,.066f),v(.022f+.005f*M,.014f,.016f)),.022f);
 d=smin(d,cone(s,v(0,.012f,.082f),v(0,-.022f,.101f),.008f,.0105f),.012f);
 d=smin(d,cone(s,v(.012f,.022f,.081f),v(.050f,.030f,.066f),.010f,.008f),.012f);
 d=smax(d,-ell(s,v(.031f,.004f,.094f),v(.022f,.011f,.016f)),.012f);
 d=smin(d,ell(s,v(.079f,-.002f,-.008f),v(.010f,.026f,.016f)),.006f);
 return d;}
static float neckd(V p){V a=add(CH.o,mul(CH.y,.13f)),b=add(HE.o,mul(HE.y,-.045f));float r=.044f+.020f*M-.008f*FEM;float d=cone(p,a,add(b,mul(HE.z,-.02f)),r+.012f,r);
 for(int s=-1;s<2;s+=2)d=smin(d,spin(p,wor(&CH,v(s*.016f,.16f,.066f)),wor(&HE,v(s*.052f,-.045f,-.02f)),.010f,.014f+.006f*M,.5f),.012f);return d;}
static float hair(V p){V q=loc(&HE,p);float cap=ell(q,v(0,.044f,-.020f),v(.086f,.098f,.098f));
 // dégage le visage
 cap=smax(cap,-(ell(q,v(0,-.030f,.105f),v(.078f,.088f,.085f))),.01f);cap=smax(cap,-(q.y+.045f+ (q.z<0?.02f:0)),.01f);
 float d=cap;for(int i=0;i<NH;i++){V pa=sub(q,HA[i]);float bl=len(sub(HB[i],HA[i]));if(len(pa)-bl-.05f>d)continue;d=smin(d,spin(q,HA[i],HB[i],0.0005f,HR[i],.18f),.006f);}return d;}
static float capeD(V p){V q=loc(&CH,p);float y=q.y-.15f;if(y>.04f)y=.04f;float dn=-y;float wdt=SW*.80f+.22f*dn+.05f*sinf(dn*5);
 float wz=-.105f-.05f*M-.20f*dn-.10f*dn*dn+ .030f*sinf(q.x*21+dn*4)*cl(dn*2.2f,0,1)+.05f*q.x*q.x*0;
 float off=.22f*dn*dn;float x=q.x-off;float bot=-1.12f+.09f*sinf(x*23)+.05f*sinf(x*57+1);
 float d=fabsf(q.z-wz)*.72f-.006f;d=mx(d,fabsf(x)-wdt);d=mx(d,q.y-.175f);d=mx(d,bot-(q.y-.15f)-0.f);return d*.8f;}
static S map(V p){S r={1e3,0};float d;
 float bd=torso(p);bd=smin(bd,neckd(p),.03f);V hq;float hd=head(p,&hq);bd=smin(bd,hd,.014f);
 for(int i=0;i<2;i++){float a=armd(p,&A[i]);bd=smin(bd,a,.014f);bd=smin(bd,hand(p,&A[i]),.008f);}
 if(stone){float n=sinf(p.x*38+sinf(p.y*27)*1.5f)*sinf(p.y*41+p.z*20)*sinf(p.z*36+p.x*11);bd-=.008f*n;}
 r.d=bd;r.m=0;
 // pantalon + ceinture
 V w=loc(&PE,p);float pel=ell(w,v(0,-.02f,-.012f),v(.160f+.012f*M+.018f*FEM,.115f,.114f));
 float pt=smin(legd(p,&L[0],.013f),legd(p,&L[1],.013f),.02f);pt=smin(pt,pel,.04f);pt=smax(pt,w.y-.055f,.008f);pt+=fold(p,.0045f);
 if(pt<r.d){r.d=pt;r.m=2;}
 V wb=v(w.x,w.y-.055f,w.z+.004f);float el=len(v(wb.x/(.146f+.016f*M+.016f*FEM),0,wb.z/(.104f+.008f*M)));d=mx(fabsf((el-1)*.10f)-.012f,fabsf(wb.y)-.017f);if(d<r.d){r.d=d;r.m=3;}
 d=box(sub(w,v(0,.055f,.112f+.008f*M)),v(.030f,.022f,.012f),.005f);if(d<r.d){r.d=d;r.m=6;}
 for(int i=0;i<2;i++){d=boot(p,&L[i]);if(d<r.d){r.d=d;r.m=3;}}
 d=horn==4?1e3f:hair(p);if(d<r.d){r.d=d;r.m=1;}
 if(top){V q=loc(&CH,p);float t=torso(p)-.007f+fold(p,.0016f);float cut=top==1?-(.158f-q.y+.0f):q.y-.085f; // débardeur / brassière
  if(top==1){float str=mn(fabsf(q.x)-(.105f+.02f*M),1);str=mx(str,-1);{float c0=.075f+SW-(.105f+.02f*M);(void)c0;}str=mn(str,(q.y-.075f));t=mx(t,str);t=mx(t,-(len(v(q.x,(q.y-.215f)*.8f,0))-.085f));t=mx(t,q.y-.215f);t=mx(t,-(w.y-.03f));}
  else{float str=mx(fabsf(fabsf(q.x)-.085f)-.018f,q.y-.19f);t=mx(t,mn(mx(q.y-.095f,-(q.y+.045f)),mx(str,-(q.y-.09f))));}
  if(t<r.d){r.d=t;r.m=4;}}
 if(wrap)for(int i=0;i<2;i++){Arm*a=&A[i];if(wrap==1&&i==0)continue;V wd=nrm(sub(a->wr,a->el));float t=dot(sub(p,a->el),wd);float x=mx(armd(p,a)-.006f-.0022f*sinf(t*260+dot(p,a->ds)*60),mx(.075f-t,t-.262f));if(x<r.d){r.d=x;r.m=7;}}
 if(paul)for(int i=0;i<2;i++){if(paul==1&&i==0)continue;V o=nrm(sub(A[i].sh,CH.o));V c=add(A[i].sh,add(mul(o,.004f),v(0,.012f,0)));
   for(int k=0;k<3;k++){V cc=add(c,add(mul(o,.012f*k),v(0,-.034f*k,0)));V q=sub(p,cc);float R0=.088f+.034f*M-.004f*k;float e=fabsf(len(q)-R0)-.006f;V n=nrm(add(o,v(0,.9f-.45f*k,0)));e=mx(e,-(dot(q,n)-R0*.42f));if(e<r.d){r.d=e;r.m=6;}}
   if(paul>=2){V n=nrm(add(o,v(0,1.1f,0)));float e=cone(p,add(c,mul(n,.08f+.03f*M)),add(c,add(mul(n,.21f+.04f*M),mul(o,.03f))),.026f,.001f);if(e<r.d){r.d=e;r.m=6;}}}
 if(cape){d=capeD(p);if(d<r.d){r.d=d;r.m=5;}}
 if(horn){V q=loc(&HE,p);V s=v(fabsf(q.x),q.y,q.z);
  if(horn==1||horn==3){V a=v(.050f,.090f,.030f),b=v(.115f,.165f,.02f),c=v(.105f,.265f,.055f);d=smin(cone(s,a,b,.024f,.017f),cone(s,b,c,.017f,.001f),.01f);}
  else if(horn==2){V a=v(.062f,.070f,.0f),b=v(.165f,.085f,-.03f),c=v(.185f,-.01f,.06f);d=smin(cone(s,a,b,.030f,.024f),cone(s,b,c,.024f,.002f),.015f);}
  else {d=1e3;for(int i=0;i<5;i++){float an=(i-2)*.42f;V a=v(sinf(an)*.055f,.085f+cosf(an)*.02f,.02f);V b=v(sinf(an)*.12f,.12f+cosf(an)*(.10f+(i==2)*.05f),.02f);d=mn(d,cone(q,a,b,.020f,.001f));}}
  if(d<r.d){r.d=d;r.m=6;}}
 return r;}
static V BBc;static float BBr;
static float hash(float a){float s=sinf(a*127.1f)*43758.5453f;return s-floorf(s);}
static void spike(V a,V b,float r){if(NH<80){HA[NH]=a;HB[NH]=b;HR[NH++]=r;}}
static void mkhair(int style){NH=0;int n=0;
 if(style==0){// court ébouriffé
  for(int i=0;i<26;i++){float a=i*2.399f,h=.35f+.65f*hash(i+3);V o=v(sinf(a)*.066f*sqrtf(1-h*h*.6f),.055f+.075f*h,-.02f+cosf(a)*.070f*sqrtf(1-h*h*.6f));V d=nrm(add(sub(o,v(0,.03f,-.02f)),v(.02f,.01f,.02f)));spike(o,add(o,mul(d,.050f+.03f*hash(i))),.018f);}
  for(int i=0;i<6;i++){float x=-.055f+.022f*i;spike(v(x,.100f,.060f),v(x*1.1f+.012f,.040f-.012f*(i&1),.100f),.015f);}}
 else if(style==1){// longues mèches en arrière / hautes
  for(int i=0;i<34;i++){float a=i*2.399f,h=hash(i+7);V o=v(sinf(a)*.068f,.060f+.070f*h,-.02f+cosf(a)*.066f);V d=nrm(v(sinf(a)*.55f+.18f,.95f*h+.25f,cosf(a)*.35f-.45f));spike(o,add(o,mul(d,.085f+.075f*hash(i*1.7f))),.021f);}
  for(int i=0;i<5;i++){float x=-.050f+.025f*i;spike(v(x,.110f,.060f),v(x*1.5f+.02f,.046f-.030f*((i+1)&1),.104f),.013f);}}
 else if(style==2){// crinière longue
  for(int i=0;i<40;i++){float a=i*2.399f,h=hash(i+11);V o=v(sinf(a)*.070f,.050f+.080f*h,-.03f+cosf(a)*.060f);V d=nrm(v(sinf(a)*.75f+.30f,.62f*h-.10f,-.62f+cosf(a)*.15f));spike(o,add(o,mul(d,.13f+.13f*hash(i*2.3f))),.024f);}
  for(int i=0;i<6;i++){float x=-.055f+.022f*i;spike(v(x,.112f,.058f),v(x*1.7f+.015f,.030f-.028f*(i&1),.104f),.013f);}}
 else if(style==3||style==4){// queue de cheval haute
  for(int i=0;i<18;i++){float a=i*2.399f,h=hash(i+2);V o=v(sinf(a)*.070f,.055f+.070f*h,-.02f+cosf(a)*.066f);spike(o,v(o.x*.4f,.118f,-.085f),.018f);}
  float L0=style==4?1.f:.62f;for(int i=0;i<12;i++){float s=(i-5.5f)/5.5f;V a=v(s*.014f,.120f,-.095f),b=v(s*.05f+.06f*L0,.155f-.05f*fabsf(s),-.18f),c=v(s*.09f+.20f*L0,-.02f-.16f*L0-.05f*hash(i),-.20f-.04f*hash(i+4));spike(a,add(b,mul(sub(c,b),.2f)),.022f);spike(b,c,.026f);}
  for(int i=0;i<6;i++){float x=-.058f+.0232f*i;spike(v(x*.8f,.115f,.056f),v(x*1.3f+.008f,(i==0||i==5)?-.045f:.040f-.012f*(i&1),(i==0||i==5)?.066f:.102f),.0135f);}}
 (void)n;}
static V hex(int c){return v(powf((c>>16&255)/255.f,1),powf((c>>8&255)/255.f,1),(c&255)/255.f);}
static void setup(void){
 // tableaux par rang
 static const int rim[8]={0x7d8bb0,0x4fd18b,0x35c9ff,0x4a7dff,0xa259ff,0xffb52e,0xff4d6d,0xf5e6ff};
 M=KIND==2?1.25f:.05f+.95f*powf(R/7.f,.85f);FEM=KIND==1;if(FEM>.5f)M*=.72f;
 SW=.150f+.082f*M-.008f*FEM;HW=.080f+.014f*M+.008f*FEM;RIM=hex(rim[R]);
 float ry=0,rx=0,rz=0,hy=0,hx=0,hz=0,py=0;V e0,w0,e1,w1,k0,a0,t0,k1,a1,t1;
 e0=v(-.20f,-1,.02f);w0=v(-.10f,-1,.22f);e1=v(.20f,-1,.02f);w1=v(.10f,-1,.22f);
 k0=v(-.12f,-1,.05f);a0=v(-.03f,-1,-.06f);t0=v(-.45f,0,1);k1=v(.12f,-1,.05f);a1=v(.03f,-1,-.06f);t1=v(.45f,0,1);
 int pose=R;if(KIND==2)pose=8+R%4;
 switch(pose){
 case 0:rx=.10f;hx=.10f;hy=.15f;break;
 case 1:ry=.35f;e0=v(-.35f,-.85f,.35f);w0=v(.25f,.85f,.55f);e1=v(.25f,-.75f,.60f);w1=v(-.35f,.85f,.55f);k0=v(-.28f,-1,.10f);a0=v(-.08f,-1,-.12f);k1=v(.22f,-1,.22f);a1=v(.06f,-1,-.22f);hx=.12f;hy=-.2f;break;
 case 2:ry=-.18f;e0=v(-.85f,-.62f,-.22f);w0=v(.80f,-.62f,.42f);e1=v(.85f,-.62f,-.22f);w1=v(-.80f,-.62f,.42f);k0=v(-.20f,-1,.02f);k1=v(.26f,-1,.10f);a1=v(.05f,-1,-.1f);hy=.25f;hz=.06f;break;
 case 3:rx=.06f;e0=v(-.62f,-.82f,-.05f);w0=v(-.12f,-.80f,.62f);e1=v(.62f,-.82f,-.05f);w1=v(.12f,-.80f,.62f);k0=v(-.36f,-1,.18f);a0=v(-.10f,-1,-.16f);k1=v(.36f,-1,.18f);a1=v(.10f,-1,-.16f);hx=.18f;break;
 case 4:ry=.42f;rz=-.08f;e1=v(.50f,-.10f,.85f);w1=v(.12f,.10f,1);e0=v(-.70f,-.55f,-.52f);w0=v(.10f,-.55f,.85f);k0=v(-.40f,-1,.02f);a0=v(-.14f,-1,-.12f);k1=v(.30f,-1,.32f);a1=v(.02f,-1,-.28f);hy=-.22f;hx=.05f;break;
 case 5:ry=-.30f;rz=.10f;e0=v(-.95f,.26f,.08f);w0=v(.42f,.95f,.10f);e1=v(.88f,-.55f,-.25f);w1=v(-.82f,-.60f,.42f);k0=v(-.14f,-1,.02f);k1=v(.42f,-1,.20f);a1=v(.06f,-1,-.22f);hy=.42f;hz=.10f;break;
 case 6:ry=.36f;rx=-.10f;rz=.12f;e0=v(-.55f,-.12f,.80f);w0=v(.62f,.86f,-.05f);e1=v(.80f,-.52f,-.55f);w1=v(.52f,-.80f,-.10f);k0=v(-.36f,-1,.16f);a0=v(-.05f,-1,-.20f);k1=v(.34f,-1,-.02f);a1=v(.18f,-1,-.18f);hy=-.30f;hx=.12f;hz=-.12f;break;
 case 7:rx=-.14f;e0=v(-.95f,-.28f,.05f);w0=v(-.55f,.62f,.52f);e1=v(.95f,-.28f,.05f);w1=v(.55f,.62f,.52f);k0=v(-.16f,-1,.05f);a0=v(.05f,-1,-.20f);k1=v(.24f,-1,.38f);a1=v(.03f,-1,-.62f);t0=v(-.3f,-.9f,.5f);t1=v(.2f,-1,.35f);hx=.20f;break;
 case 8:rx=.12f;e0=v(-.85f,-.52f,.1f);w0=v(-.1f,-.75f,.7f);e1=v(.85f,-.52f,.1f);w1=v(.1f,-.75f,.7f);k0=v(-.42f,-1,.2f);a0=v(-.05f,-1,-.2f);k1=v(.42f,-1,.2f);a1=v(.05f,-1,-.2f);hx=.2f;break;
 case 9:ry=.25f;e0=v(-.95f,-.05f,.25f);w0=v(-.75f,.25f,.75f);e1=v(.8f,-.65f,.1f);w1=v(.2f,-.8f,.6f);k0=v(-.35f,-1,.1f);k1=v(.4f,-1,.25f);a1=v(.05f,-1,-.25f);hx=.1f;break;
 case 10:rx=.05f;e0=v(-.9f,-.18f,.10f);w0=v(-.62f,-.25f,.75f);e1=v(.9f,-.18f,.10f);w1=v(.62f,-.25f,.75f);k0=v(-.4f,-1,.1f);k1=v(.4f,-1,.1f);hx=.05f;break;
 default:ry=-.3f;rx=.1f;e1=v(.55f,-.05f,.85f);w1=v(.15f,.2f,1);e0=v(-.8f,-.55f,-.3f);w0=v(-.2f,-.7f,.6f);k0=v(-.4f,-1,.2f);a0=v(-.05f,-1,-.2f);k1=v(.35f,-1,.1f);hx=.15f;hy=.2f;}
 PE=frame(v(0,.98f,0),py+ry*.25f,0,-rz*.5f);
 V hp0=wor(&PE,v(-HW,-.045f,0)),hp1=wor(&PE,v(HW,-.045f,0));setleg(0,hp0,k0,a0,t0);setleg(1,hp1,k1,a1,t1);
 CH=frame(v(0,0,0),ry,rx,rz);CH.o=add(PE.o,add(mul(PE.y,.10f),mul(CH.y,.275f)));
 setarm(0,wor(&CH,v(-SW,.128f,-.012f)),e0,w0);setarm(1,wor(&CH,v(SW,.128f,-.012f)),e1,w1);
 HE=frame(v(0,0,0),ry*.4f+hy,hx,hz);HE.o=add(wor(&CH,v(0,.235f,-.005f)),add(mul(HE.y,.118f),mul(HE.z,.018f)));
 HC=HE.o;HRR=.45f;
 // tenues
 cape=(KIND<2&&R>=6);top=KIND==1?2:(KIND==0&&R<=1?1:0);wrap=KIND<2?(R>=5?2:R>=3?1:0):0;paul=KIND<2?(R>=7?2:R>=4?1:0):(R%4==1||R%4==3?2:0);tattoo=KIND<2&&R>=6;horn=KIND==2?1+R%4:(R==7?5:0);claw=KIND==2;stone=KIND==2&&R%4==1;
 mkhair(KIND==1?(R>=4?4:3):KIND==2?2:(R<=2?0:R<=5?1:2));
 COLS[0]=KIND==1?hex(0xf0c2a2):hex(0xf2c9a8);COLS[1]=hex(R>=7?0xe9e4ff:R==5?0x3a2350:R==4?0x2a1c4e:0x20243c);COLS[2]=hex(R>=6?0x1c1730:R>=3?0x2a3050:0x4a5878);COLS[3]=hex(0x2b2436);COLS[4]=hex(R<=1?0xd4dbe8:R<=4?0x30406e:0x3a1f4d);COLS[5]=hex(R>=7?0x40256e:0x6e1530);COLS[6]=hex(R>=7?0xe6c15a:0x8f9bbd);COLS[7]=hex(0xd8d2c6);
 if(KIND==2){int b=R%4;static const int sk[4]={0xa8323a,0x6d7688,0x3f7fa8,0x5b3a86},rm[4]={0xff7a2e,0xffc23d,0x7df0ff,0xe05bff},pn[4]={0x2a1218,0x2c2a33,0x15263a,0x1b1230};COLS[0]=hex(sk[b]);RIM=hex(rm[b]);COLS[2]=hex(pn[b]);COLS[1]=hex(b==2?0xd8f4ff:0x17121f);COLS[6]=hex(b==1?0x4a4640:b==2?0xbfeaff:0x2d2530);COLS[3]=hex(0x1d1820);}
}
int main(int c,char**g){KIND=atoi(g[1]);R=atoi(g[2]);int W=atoi(g[3]),H=atoi(g[4]),ss=atoi(g[5]);setup();int w=W*ss,h=H*ss,N=w*h;
 float*Z=malloc(N*4);unsigned char*MI=calloc(N,1);V*NO=malloc(N*sizeof(V));V*C=calloc(N,sizeof(V));float*AL=calloc(N,4);
 V cam=v(0,1.02f-.11f*R,5.2f),tg=v(0,R>=6&&KIND<2?1.03f:1.0f,0);if(KIND==2)tg.y=cam.y=1.05f;V fw=nrm(sub(tg,cam)),ri=nrm(cross(fw,v(0,1,0))),up=cross(ri,fw);float fov=(KIND==2?1.34f:R>=7?1.17f:1.08f)/5.2f;
 V key=nrm(v(-.55f,.80f,.62f)),rl=nrm(v(.85f,.35f,-.62f)),rl2=nrm(v(-.9f,.1f,-.55f));
 #pragma omp parallel for schedule(dynamic,8)
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){int k=j*w+i;float x=((i+.5f)/w*2-1)*fov*w/h,y=(1-(j+.5f)/h*2)*fov;V rd=nrm(add(fw,add(mul(ri,x),mul(up,y))));float t=4.0f;S s;int hit=0;Z[k]=99;
  for(int n=0;n<130;n++){V p=add(cam,mul(rd,t));s=map(p);if(s.d<.0007f*t*.4f){hit=1;break;}t+=s.d*.78f;if(t>6.9f)break;}
  if(!hit)continue;V p=add(cam,mul(rd,t));float e=.0012f;V k1=v(1,-1,-1),k2=v(-1,-1,1),k3=v(-1,1,-1),k4=v(1,1,1);
  V n=nrm(add(add(mul(k1,map(add(p,mul(k1,e))).d),mul(k2,map(add(p,mul(k2,e))).d)),add(mul(k3,map(add(p,mul(k3,e))).d),mul(k4,map(add(p,mul(k4,e))).d))));
  float ao=0;for(int a=1;a<=4;a++){float q=.014f*a*a*.7f+.006f;ao+=(q-map(add(p,mul(n,q))).d)/q*(.34f);}ao=cl(1-ao*.9f,0,1);
  float sh=1,ts=.02f;for(int a=0;a<34;a++){float q=map(add(p,add(mul(n,.004f),mul(key,ts)))).d;if(q<.0012f){sh=0;break;}ts+=mx(q,.006f);if(ts>1.1f)break;}
  Z[k]=t;MI[k]=s.m+1;NO[k]=n;AL[k]=1;float nl=dot(n,key);float l=nl*.5f+.5f;l*=mixf(.55f,1,ao);
  V b=COLS[s.m];V shd=v(b.x*.40f,b.y*.32f,b.z*.52f),mid=v(b.x*.70f,b.y*.60f,b.z*.74f);V col;
  float a1=cl((l-.40f)/.035f,0,1),a2=cl((l-.60f)/.035f,0,1);if(!sh){a2=0;a1*=.35f;}
  col=add(mul(shd,1-a1),mul(add(mul(mid,1-a2),mul(b,a2)),a1));
  // hachures/trame manga dans l'ombre
  if(a1<.5f&&s.m!=1){float u=(i*.7071f+j*.7071f)/(ss*3.6f),vv=(i*.7071f-j*.7071f)/(ss*3.6f);float dt=len(v(u-floorf(u)-.5f,vv-floorf(vv)-.5f,0));if(dt<.27f)col=mul(col,.80f);}
  V hv=nrm(sub(key,rd));float sp=dot(n,hv);float tsp=s.m==6?.90f:s.m==1?.93f:s.m==0?.972f:s.m==3?.965f:2;if(sp>tsp&&sh)col=add(mul(col,.35f),mul(s.m==1?RIM:v(1,.97f,.92f),.62f));
  float fr=1-fabsf(dot(n,rd));float r1=cl((mx(dot(n,rl),0)*powf(fr,1.4f)-.16f)/.05f,0,1),r2=cl((mx(dot(n,rl2),0)*powf(fr,1.8f)-.22f)/.05f,0,1);
  float ra=mx(r1,r2*.75f)*cl((ao-.25f)*2.5f,0,1);col=add(mul(col,1-ra*.88f),mul(RIM,ra*.95f));
  V q=loc(&HE,p);int face=s.m==0&&len(q)<.16f;
  if(face&&q.z>.03f){float ax=fabsf(q.x),X=(ax-.032f)/.0205f,ey=.004f+(ax-.032f)*.22f;float Y=(q.y-ey)/(FEM>.5f?.0105f:.0082f);float eye=X*X+Y*Y;
   int glow=KIND==2||R>=3;
   if(ax>.010f&&ax<.056f){if(eye<1){V ir=glow?add(mul(RIM,.75f),v(.25f,.25f,.25f)):v(.96f,.96f,.98f);col=ir;float ix=(ax-.030f)/.0085f;if(ix*ix+Y*Y*.7f<1)col=glow?v(1,1,1):mul(RIM,.55f);if(ix*ix+Y*Y*.7f<.22f&&!glow)col=v(.05f,.05f,.1f);if(Y>.55f)col=v(.06f,.04f,.08f);MI[k]=30;}
    else if(eye<1.75f&&Y>.2f)col=v(.06f,.04f,.08f);
    float by=q.y-(.024f+(ax-.03f)*(.30f));if(fabsf(by)<.0042f*(1.25f-(ax-.012f)*14)&&ax>.011f&&ax<.057f)col=mul(COLS[1],R>=7?.55f:.7f);}
   if(ax<.020f+.004f*M&&fabsf(q.y+.056f+ax*.10f*(R>=4?-1.2f:1))<.0021f&&q.z>.05f)col=v(.22f,.07f,.09f);
   if(KIND==2&&ax<.040f&&fabsf(q.y+.055f-ax*.25f)<.010f*(1-ax*18)+.001f)col=(sinf(q.x*420)>.2f)?v(1,.95f,.85f):mul(RIM,.9f);
  }
  if(tattoo&&s.m==0&&!face){V z=loc(&CH,p);float a=fabsf(z.x);float ln=fabsf(sinf(z.y*30+a*26))-.0f;if(z.z>0&&ln<.085f&&a>.05f&&z.y>-.02f&&z.y<.17f){col=add(mul(RIM,.8f),v(.2f,.2f,.2f));}
   for(int m=0;m<2;m++){float ta=dot(sub(p,A[m].sh),nrm(sub(A[m].el,A[m].sh)));V dd=sub(p,add(A[m].sh,mul(nrm(sub(A[m].el,A[m].sh)),ta)));if(len(dd)<.12f&&ta>.13f&&ta<.27f){float an=atan2f(dot(dd,A[m].ds),dot(dd,A[m].df));if(fabsf(sinf(ta*52+an*1.0f))<.13f)col=add(mul(RIM,.8f),v(.2f,.2f,.2f));}}}
  if(stone&&s.m==0){float n1=sinf(p.x*21+sinf(p.y*17)*2.1f)+sinf(p.y*26+sinf(p.x*15+p.z*12)*1.8f);if(fabsf(n1)<.10f)col=add(mul(RIM,.85f),v(.1f,.08f,0));}
  C[k]=col;}
 // encrage
 V*O=malloc(N*sizeof(V));float*OA=malloc(N*4);int rad=ss>1?ss:1;
 #pragma omp parallel for
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){int k=j*w+i;float ink=0;int outer=0;
  for(int o=0;o<8;o++){static const int dx[8]={1,-1,0,0,1,1,-1,-1},dy[8]={0,0,1,-1,1,-1,1,-1};int a=i+dx[o]*rad,b=j+dy[o]*rad;if(a<0||b<0||a>=w||b>=h)continue;int q=b*w+a;
   if(!MI[k]&&MI[q])outer=1;if(MI[k]&&!MI[q])ink=1;if(MI[k]&&MI[q]){if(MI[k]!=MI[q]&&MI[k]!=30&&MI[q]!=30)ink=mx(ink,.9f);if(Z[q]-Z[k]>.028f)ink=1;float dn=dot(NO[k],NO[q]);if(dn<.60f&&MI[k]!=2)ink=mx(ink,.62f);}}
  if(outer){O[k]=v(.03f,.02f,.06f);OA[k]=1;}else{V z=v(.05f,.03f,.09f);O[k]=add(mul(C[k],1-ink),mul(z,ink));OA[k]=AL[k];}}
 unsigned char*out=malloc(W*H*4);
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){V s=v(0,0,0);float a=0;for(int b=0;b<ss;b++)for(int d=0;d<ss;d++){int k=(j*ss+b)*w+i*ss+d;s=add(s,mul(O[k],OA[k]));a+=OA[k];}
  unsigned char*q=out+(j*W+i)*4;if(a>0)s=mul(s,1/a);q[0]=cl(s.x,0,1)*255;q[1]=cl(s.y,0,1)*255;q[2]=cl(s.z,0,1)*255;q[3]=a/(ss*ss)*255;}
 FILE*f=fopen(g[6],"wb");fwrite(out,1,W*H*4,f);fclose(f);return 0;}
