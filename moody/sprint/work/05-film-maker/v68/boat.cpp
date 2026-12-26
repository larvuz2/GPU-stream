// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// Drawn with the code of style 503 of petergpt/cpp-3d-styles (MIT, Copyright (c) 2026 petergpt and contributors),
// which `cutroom codefilm extract 503` puts beside it; some of its drawing calls are repeated here.

// V68, "The paper boat and the drain", 16 s at 30 fps: takes WIDTH HEIGHT FIRST COUNT, writes RGB frames.
// A whirlpool swallows a leaf, the boat sails at it, a twig holds it and snaps, and a tram's wave throws it clear.
// The sample it grew from is the Scout's (`trials/fresh-agents/src/boat.cpp` on `claude/sprint-12-scout`).
#include "blocks.hpp"
#include "coach.hpp"
#include "rain.hpp"

constexpr float HZ=.36f, LENS=1.38f, DRAIN=8.44f, KERB=5.735f, BX=5.50f;
// The eye of the whirlpool, just downstream of the twig.
constexpr float EX=5.50f, EZ=DRAIN-.12f;
// The seconds of the two turns: the twig snaps, the wave reaches the boat.
constexpr float SNAP=7.6f, HIT=10.05f;
// Smooth track through {second, value} marks (monotone Hermite, so holds do not overshoot).
float track2(float t,const vector<pair<float,float>>&m){
 int n=m.size(); if(t<=m[0].first)return m[0].second; if(t>=m[n-1].first)return m[n-1].second;
 int i=0; while(t>m[i+1].first)i++;
 auto slope=[&](int k){ if(k==0)return (m[1].second-m[0].second)/(m[1].first-m[0].first);
  if(k==n-1)return (m[n-1].second-m[n-2].second)/(m[n-1].first-m[n-2].first);
  float a=(m[k].second-m[k-1].second)/(m[k].first-m[k-1].first),b=(m[k+1].second-m[k].second)/(m[k+1].first-m[k].first);
  return a*b<=0?0.f:2*a*b/(a+b);};
 float h=m[i+1].first-m[i].first,u=(t-m[i].first)/h,u2=u*u,u3=u2*u;
 return (2*u3-3*u2+1)*m[i].second+(u3-2*u2+u)*h*slope(i)+(-2*u3+3*u2)*m[i+1].second+(u3-u2)*h*slope(i+1);
}
struct State{float bz,bx,by,yaw,roll,pitch,cz,ey,wave,sweep,dip,strain;};
State at(float t){
 State s;
 s.bz=track2(t,{{0,10.45f},{1.6f,10.0f},{3.2f,9.35f},{4.4f,8.86f},{4.9f,8.74f},{6.0f,8.76f},{7.5f,8.71f},{8.1f,8.50f},{9.0f,8.45f},{9.9f,8.43f},{10.5f,8.05f},{11.4f,7.25f},{12.6f,6.55f},{14.0f,6.22f},{16,6.05f}});
 s.cz=track2(t,{{0,6.98f},{2.0f,6.93f},{4.8f,7.04f},{7.0f,7.12f},{8.4f,7.22f},{9.8f,7.12f},{10.8f,6.5f},{12.2f,5.45f},{14.0f,4.98f},{16,4.86f}});
 s.ey=track2(t,{{0,.68f},{4.5f,.64f},{7.5f,.60f},{10,.60f},{12.5f,.52f},{16,.51f}});
 float stuck=S(4.6f,4.95f,t)*(1-S(SNAP,SNAP+.15f,t));
 s.dip=S(SNAP+.05f,SNAP+.7f,t)*(1-S(HIT-.15f,HIT+.05f,t));
 s.strain=S(5.0f,SNAP,t);
 s.bx=track2(t,{{0,5.47f},{1.0f,5.36f},{2.2f,5.56f},{3.3f,5.40f},{4.6f,5.50f},{7.5f,5.51f},{8.2f,5.56f},{9.9f,5.55f},{11.2f,5.42f},{13,5.47f},{16,5.44f}});
 float tug=sinf(t*11.f)*max(stuck,s.dip);
 s.bx+=.006f*tug+.038f*s.dip*sinf((t-SNAP)*5.f); s.bz+=.030f*s.dip*cosf((t-SNAP)*5.f); s.bz-=.010f*stuck*s.strain*max(0.f,sinf(t*5.3f));
 // a lazy sway while free, broadside against the twig, then dragged round by the eye
 s.yaw=track2(t,{{0,.55f},{1.4f,.15f},{2.4f,.80f},{3.4f,-.30f},{4.9f,.17f},{5.6f,.06f},{6.5f,.28f},{7.5f,.12f},{8.5f,.44f},{9.9f,.67f},{11.0f,.34f},{12.5f,.17f},{16,.02f}})+.035f*tug;
 float hop=bump((t-HIT)*3.6f);
 s.by=-.012f+.009f*sinf(t*6.1f)+.19f*hop-.068f*s.dip-.012f*stuck*s.strain;
 s.roll=.07f*sinf(t*4.3f)-.17f*stuck*s.strain-.55f*s.dip+.06f*tug+.30f*bump((t-HIT)*4.5f)-.18f*bump((t-HIT-.55f)*4.5f);
 s.pitch=.05f*sinf(t*5.1f+1)+.20f*bump((t-4.85f)*6)-.16f*bump((t-5.15f)*6)+.22f*s.dip*(1+.3f*sinf(t*7))+.24f*bump((t-HIT+.12f)*5)-.18f*bump((t-HIT-.4f)*5);
 s.wave=track2(t,{{8.6f,12.6f},{9.4f,10.3f},{HIT,8.62f},{10.5f,7.9f},{11.4f,6.6f},{12.4f,5.0f},{16,1.f}});
 s.sweep=S(8.6f,9.8f,t)*(1-.7f*S(11.0f,12.6f,t));
 return s;
}
const V paper{.93f,.84f,.66f};
struct Scene{
 Frame &r; State s; float t;
 // Paper: warm key from the front left, teal rim from the street, a little light of its own.
 V paperLight(V n,V p,float shade){
  if(dot(n,r.eye-p)<0)n=-n;
  float key=max(0.f,dot(n,norm(V(-.55f,.7f,-.65f)))), rim=max(0.f,dot(n,norm(V(.8f,.3f,.45f))));
  float back=max(0.f,dot(n,norm(V(-.2f,.5f,.9f))));
  V c=paper*(V(.085,.11,.16)+V(1,.83,.6)*(.50f*key)+aqua*(.04f*rim)+V(.30,.10,.07)*back*.5f+amber*(.40f*s.sweep*back+.14f*s.sweep));
  float grain=.93f+.14f*n2(p.x*240+p.y*130,(p.z-s.bz)*240+p.y*200);
  return c*(shade*grain);
 }
 void sheet(V a,V b,V c,float sa,float sb,float sc){
  V n=norm(cross(b-a,c-a));
  const int N=14;
  auto P=[&](int i,int j){V p=a+(b-a)*(float(i)/N)+(c-a)*(float(j)/N);float sh=sa+(sb-sa)*float(i)/N+(sc-sa)*float(j)/N;return r.pt(p,paperLight(n,p,sh));};
  for(int i=0;i<N;i++)for(int j=0;i+j<N;j++){
   r.tri(P(i,j),P(i+1,j),P(i,j+1));
   if(i+j<N-1)r.tri(P(i+1,j),P(i+1,j+1),P(i,j+1));
  }
 }
 void boat(){
  // local x runs bow to stern, z across the beam
  auto W=[&](float x,float y,float z){
   V p={x,y,z}; p=p.rx(s.roll).rz(s.pitch).ry(s.yaw);
   return p+V(s.bx,s.by,s.bz);
  };
  const float K=1.2f,L=.19f*K,H=.11f*K,B=.072f*K;
  V bow=W(-L,H*1.08f,0),stern=W(L,H*1.08f,0),k1=W(-L*.52f,0,0),k2=W(L*.52f,0,0),apex=W(0,.262f*K,0);
  for(int side:{-1,1}){
   V g=W(0,H*.80f,B*side), k=W(0,0,B*.55f*side);
   sheet(bow,k1,g,1.12f,.74f,1.04f); sheet(k1,k,g,.72f,.78f,1.0f); sheet(k,k2,g,.78f,.70f,1.02f); sheet(k2,stern,g,.72f,1.12f,1.0f);
   V f1=W(-L*.50f,H*.72f,B*.55f*side),f2=W(L*.50f,H*.72f,B*.55f*side),mid=W(0,H*.72f,B*.30f*side);
   sheet(f1,mid,apex,.80f,.96f,1.12f); sheet(mid,f2,apex,1.06f,.84f,1.18f);
   // folded edges catch the light
   V edge=paper*(.55f+.25f*s.sweep);
   r.line(bow,g,.0017f,edge);r.line(g,stern,.0017f,edge);r.line(f1,apex,.0014f,edge*.8f);r.line(f2,apex,.0014f,edge*.8f);
   r.line(mid,apex,.0010f,paper*.16f);
   r.line(W(-L*.86f,H*.72f,B*.22f*side),W(0,H*.45f,B*.86f*side),.0009f,paper*.17f);
   r.line(W(L*.86f,H*.72f,B*.22f*side),W(0,H*.45f,B*.86f*side),.0009f,paper*.17f);
  }
 }
 void stick(V a,V b,float ra,float rb){
  r.tube(a,b,ra,rb,[&](V p,V n,float){
   float wet=powf(max(0.f,dot(n,norm(V(-.3f,.8f,-.3f)))),7);
   return V(.050,.028,.014)*(.35f+.8f*max(0.f,n.y)+.5f*n2(p.x*90,p.z*90))+V(.5,.42,.3)*(wet*(.5f+s.sweep));},12);
 }
 void leaf(V o,float ang,float size,V col){
  V u=V(cosf(ang),0,sinf(ang))*size,v=V(-sinf(ang),0,cosf(ang))*size*.55f;
  V tip=o+u+Y*.014f,tail=o-u,l=o+v+Y*.022f,q=o-v+Y*.008f;
  r.tri(o,tip,l,col*1.25f);r.tri(o,l,tail,col*.9f);r.tri(o,tail,q,col*.6f);r.tri(o,q,tip,col*.75f);
  r.line(tail,tip+u*.25f,size*.035f,col*1.8f);
 }
 // A twig wedged across the gutter. It bows under the boat, snaps, and the loose end goes down the eye.
 void snag(){
  float bend=S(5.0f,SNAP,t)*(1-S(SNAP,SNAP+.1f,t)), shiver=bend*.006f*sinf(t*47.f)*S(6.0f,SNAP,t);
  V root={KERB+.01f,.058f,DRAIN+.17f};
  V dir=norm(V(-1,0,-.36f));
  V mid=root+dir*.22f+V(0,-.014f,shiver-.070f*bend), end=root+dir*.47f+V(0,-.060f,-.02f*bend);
  V k1=mix(root,mid,.45f)+V(0,.012f,-.020f-.045f*bend+shiver),k2=mix(mid,end,.5f)+V(0,.012f,.025f-.045f*bend+shiver);
  stick(root,k1,.021f,.017f);stick(k1,k1+V(.01f,.040f,-.07f),.007f,.002f);
  // the loose end: pulled into the eye, spun once, and under
  float go=S(SNAP,SNAP+1.1f,t), sink=S(SNAP+.9f,SNAP+1.8f,t);
  V c=mix(k1,end,.5f), to=V(EX,0,EZ);
  auto M=[&](V p){V q=(p-c).ry(go*5.2f); if(sink>0){q.y-=sink*q.x*.6f;} return mix(c,to+V(0,.012f,0),go)+q*(1-.35f*sink)+V(0,-.17f*sink,0);};
  stick(M(k1),M(mid),.017f,.015f);stick(M(mid),M(k2),.015f,.011f);stick(M(k2),M(end),.011f,.005f);
  stick(M(k2),M(k2+V(-.07f,.045f,.02f)),.007f,.002f);stick(M(mid),M(mid+V(-.055f,.095f,-.015f)),.011f,.004f);
  if(t<SNAP+1.6f)leaf(M(mix(k1,mid,.6f)+V(0,-.018f,-.03f)),.6f+go*5,.050f,V(.30,.085,.012));
  // splinters at the break
  float a=t-SNAP; if(a>=0&&a<.45f){RNG q{23};
   for(int i=0;i<40;i++){V v={q(-.45f,.3f),q(.15f,.9f),q(-.5f,.2f)};
    V p=k1+v*a+V(0,-1.9f*a*a,0); r.line(p,p+v*.03f,q(.0015f,.0038f),V(.85,.62,.36)*(1-a));}}
 }
 // The leaf the drain takes first: it rides the spiral in and goes under before the second is out.
 void victim(){
  if(t>2.6f)return;
  float k=sat((t+.7f)/2.6f);
  float rad=.25f*(1-k)+.012f, ang=-2.6f+10.5f*powf(k,1.5f);
  float sink=S(.70f,1.f,k);
  V o={EX+cosf(ang)*rad,.014f+.03f*sink-.16f*S(.35f,1.f,sink),EZ+sinf(ang)*rad};
  V u=V(cosf(ang+1.9f),-1.1f*sink,sinf(ang+1.9f))*(.100f*(1-.35f*sink)),v=V(-u.z,0,u.x);
  const float edge[][2]={{1.15f,0},{.62f,.22f},{.55f,.62f},{.12f,.45f},{-.22f,.74f},{-.45f,.36f},{-.85f,.30f},{-.78f,0},{-.85f,-.30f},{-.45f,-.36f},{-.22f,-.74f},{.12f,-.45f},{.55f,-.62f},{.62f,-.22f}};
  auto at_=[&](int n){const float *e=edge[n%14];return o+u*e[0]+v*e[1]+Y*(.022f*fabsf(e[1]));};
  V col=V(.90,.30,.008);
  for(int n=0;n<14;n++)r.tri(o+Y*.004f,at_(n),at_(n+1),col*(n<7?1.15f:.72f)*(n%2?.9f:1.f));
  r.line(o-u*1.25f,o+u*1.05f,.0030f,V(.20,.05,.004));
  for(int k:{2,4,10,12})r.line(o,at_(k),.0016f,V(.35,.09,.006));
 }
 void kerb(){
  RNG rnd{77};
  auto stone=[&](V p,V n){
   float g=.55f+.6f*n2(p.x*60+p.y*90,p.z*60)+.5f*n2(p.x*9,p.z*9+p.y*14);
   float wet=powf(n2(p.z*23+p.y*5,p.y*40),6);
   V hue=mix(V(.035,.070,.092),V(.10,.055,.028),.5f+.5f*sinf(p.z*1.9f));
   float near=bump((p.z-s.bz)*1.3f);
   return hue*(g*(n.y>.5f?1.15f:.62f))+V(.30,.34,.38)*(wet*.20f)+amber*(s.sweep*.035f*g)+amber*(.022f*near);
  };
  float z=4.2f;
  while(z<24){
   float len=rnd(.55f,.85f); float z1=z+len-.014f;
   // the inlet: a dark mouth cut under the kerb stone
   float y0=(z<DRAIN+.25f&&z1>DRAIN-.34f)?-1:0;
   auto quadm=[&](V o,V a,V b,V n,int na,int nb){ r.mesh(na,nb,[&](float u,float v){V p=o+a*u+b*v;return r.pt(p,stone(p,n));}); };
   int seg=z<12?40:6;
   quadm({KERB,0,z},{0,0,z1-z},{0,.158f,0},{-1,0,0},seg,8);
   quadm({KERB,.158f,z},{0,0,z1-z},{.022f,.022f,0},{-.5f,1,0},seg,2);
   quadm({KERB+.022f,.180f,z},{0,0,z1-z},{.20f,0,0},{0,1,0},seg,10);
   quadm({KERB+.236f,.178f,z},{0,0,z1-z},{1.7f,0,0},{0,1,0},seg/2+1,24);
   z+=len;
   (void)y0;
  }
  V mouth=V(0);
  r.quad({KERB-.003f,0,DRAIN-.38f},{KERB-.003f,0,DRAIN+.10f},{KERB-.003f,.135f,DRAIN+.10f},{KERB-.003f,.135f,DRAIN-.38f},mouth);
  V iron=V(.20,.22,.24)*(1+1.6f*s.sweep);
  r.line({KERB-.006f,.142f,DRAIN-.40f},{KERB-.006f,.142f,DRAIN+.12f},.009f,iron*1.5f);
  for(int i=0;i<4;i++){float zz=DRAIN-.31f+i*.115f;r.line({KERB-.007f,0,zz},{KERB-.007f,.138f,zz},.007f,iron*.6f);}
 }
 // Drops thrown up where the hull slaps down off the lip.
 void splash(){
  float a=t-HIT; if(a<0||a>.6f)return;
  RNG q{51}; float z0=at(HIT).bz,x0=at(HIT).bx;
  for(int i=0;i<240;i++){
   float ang=q(0,TAU),v=q(.15f,.55f),up=q(.4f,1.3f);
   V p={x0+cosf(ang)*(.10f+v*a),up*a-2.6f*a*a,z0+sinf(ang)*(.07f+v*a)};
   if(p.y<0)continue;
   r.line(p,p+V(cosf(ang)*v,up-5.2f*a,sinf(ang)*v)*.014f,q(.0012f,.0032f),V(.55,.72,.80));
  }
 }
 // Two leaves waiting where the boat will end up, so that its speed shows.
 void drift(){
  const float z[]={5.95f,5.62f},x[]={5.22f,5.66f};
  for(int i=0;i<2;i++)leaf(V(x[i],.004f,z[i]-(t-11)*.03f),i*2.1f+t*.3f,.040f,i?V(.28,.075,.01):V(.13,.045,.008));
 }
 // The surge: a rolling crest of water with foam and thrown drops.
 void surge(){
  float z0=s.wave; if(t<8.6f||z0>12.4f||z0<s.cz+.25f)return;
  float amp=.095f*S(8.6f,9.4f,t)*(1-S(11.3f,12.4f,t));
  if(amp<.004f)return;
  auto pt=[&](float u,float v){
   float x=mix(5.20f,KERB,u),q=v*2-1;
   float lump=.62f+.75f*n2(x*13,t*7);
   float h=amp*lump*expf(-sq((q+.25f)*2.4f))*S(0,.22f,u);
   return V(x,h-.004f,z0+q*.22f+.05f*sinf(x*9)+(u-.5f)*(u-.5f)*.5f);
  };
  r.opacity=.45f;
  r.mesh(60,22,[&](float u,float v){
   V p=pt(u,v); float h=p.y/(amp+.001f);
   float foam=S(.35f,.85f,h*.8f+1.1f*(fb(p.x*42,p.z*42-t*7,3)-.45f));
   V water=mix(V(.035,.13,.17),V(.34,.25,.12),.3f*s.sweep+.3f*h*s.sweep);
   return r.pt(p,water*(.5f+1.4f*h)+V(.62,.72,.74)*(foam*(.45f+.4f*s.sweep)));
  });
  r.opacity=1;
  RNG q{913};
  for(int i=0;i<900;i++){
   float x=q(5.2f,KERB),lump=.4f+n2(x*13,t*7);
   V p={x,amp*lump*q(.3f,1.f)*S(5.2f,5.35f,x),z0+q(-.10f,.05f)+.05f*sinf(x*9)};
   r.line(p,p+V(q(-.006f,.006f),.002f,0),q(.0012f,.0030f),V(.55,.70,.76)*(.5f+.5f*q()));
  }
  for(int i=0;i<260;i++){
   float x=q(5.2f,KERB),life=fr(q()+t*q(1.8f,3.2f));
   V p={x+q(-.06f,.06f)*life,amp*.8f+life*(1-life)*q(.1f,.55f),z0-.02f-life*q(.0f,.3f)};
   float rad=q(.0012f,.0042f)*(1-life*.6f);
   r.line(p,p+V(0,(2*life-1)*.018f,.006f),rad,mix(V(.45,.62,.72),V(1,.75,.45),s.sweep*q())*.75f);
  }
 }
};
struct Night{
 int w,h,W,H; Frame r,m; const int SS=2; float focal,cx,cy;
 Night(int w,int h):w(w),h(h),W(w*2),H(h*2),r(W,H),m(W,H){focal=LENS*W;cx=W*.5f;cy=H*HZ;}
 void expose(int f){
  float t=f/30.f; State s=at(t);
  float ey=s.ey+.008f*sinf(t*1.7f), ex=5.40f+.012f*sinf(t*.9f)+.035f*S(3.5f,5.f,t)*(1-S(10.f,11.5f,t));
  float tramT=(17.f-track2(t,{{0,30},{7.2f,28},{8.6f,20},{9.8f,10},{11.2f,-2},{13,-18},{16,-32}}))/8.f;
  for(Frame *b:{&r,&m}){
   fill(b->c.begin(),b->c.end(),V(0));fill(b->depth.begin(),b->depth.end(),1e9f);
   b->eye={ex,b==&r?ey:-ey,s.cz};b->dir=Z;b->up=Y;b->rt=X;b->cx=cx;b->cy=cy;b->focal=focal;b->near=.12f;
   Set(*b).street();
   if(t>6.4f){Car car(*b,tramT);b->opacity=S(6.4f,8.0f,t);car.render();b->opacity=1;}
   Scene sc{*b,s,t};
   sc.kerb();sc.snag();sc.victim();sc.boat();sc.drift();
   air(*b,s,b==&m);
  }
  Buffer out(w,h); vector<float> zz(w*h,1e9f);
  Frame g=r;
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   int k=j*W+i; V c=r.c[k]; float d=r.depth[k];
   float v=(j+.5f-cy)/focal;
   if(v>.0015f){float gz=ey/v; if(gz<d){c=ground(i,j,gz,ex,ey,s,t);d=gz;}}
   g.c[k]=c; g.depth[k]=d;
  }
  Scene{g,s,t}.surge();Scene{g,s,t}.splash();
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   int k=j*W+i; out(i/2,j/2)+=g.c[k]*.25f; float &q=zz[(j/2)*w+i/2]; q=min(q,g.depth[k]);
  }
  rain(out,zz,s,t,ex,ey);
  print(out,zz,s,ey,f);
 }
 void air(Frame &b,const State &s,bool inv){
  for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   int k=j*W+i; float d=b.depth[k];
   float u=float(i)/W-.5f,v=float(j)/H;
   float fog=1-expf(-.020f*max(0.f,min(d,90.f)-4));
   // sunset between the buildings, violet haze below it
   V a=V(.085,.036,.062)*(.6f+.9f*bump(u*3.5f)+.3f*v);
   if(d>=1e6){a=mix(V(.030,.022,.085),V(.62,.20,.060),powf(sat(v/HZ),2.2f));fog=1;}
   a+=V(.30,.095,.030)*bump((u+.03f)*4.5f)*bump((v-HZ+.02f)*7);
   b.c[k]=mix(b.c[k],a,fog);
  }
 }
 V ground(int i,int j,float d,float ex,float ey,const State &s,float t){
  float x=ex+d*(i+.5f-cx)/focal, z=s.cz+d;
  float gutter=S(5.10f,5.24f,x+.07f*(n2(z*3.1f,x*4)-.5f));
  float grain=n2(x*70,z*58),grit=h2(int(floorf(x*190)),int(floorf(z*170)));
  float pool=S(.36f,.57f,fb(x*1.3f,z*.9f,5)+.07f*(grain-.5f));
  float wet=max(pool,gutter);
  float rough=(.004f+.024f*(1-wet))*(.3f+.55f*grain+.6f*grit);
  float dx=(n2(x*9,z*7)-.5f)*.012f+(grit-.5f)*rough*.7f, dy=(grit-.5f)*rough*2.0f+(n2(x*6,z*19)-.5f)*.012f;
  // the gutter stream runs toward the camera
  float run=z+t*.85f;
  float n1=n2(x*24+.4f*sinf(run*5),run*9),n3=n2(x*52,run*21);
  dx+=gutter*((n1-.5f)*.026f+(n3-.5f)*.012f); dy+=gutter*((n2(x*19+7,run*13)-.5f)*.045f+(n3-.5f)*.022f);
  float rx=0,ry=0; if(d<9)rainRipple(x,z,t,rx,ry); dx+=rx; dy+=ry;
  // rings and wake around the hull
  float bx=x-s.bx,bz=z-s.bz,dist=sqrtf(bx*bx+bz*bz*1.2f+1e-6f);
  float ring=sinf(95*dist-t*17)*bump((dist-.22f)*7.5f)*(1-bump((t-HIT)*4));
  dx+=ring*bx/dist*.022f; dy+=ring*bz/dist*.04f;
  float behind=bz; float wake=0;
  if(behind>0&&behind<1.3f){float spread=.07f+.20f*behind; wake=bump((fabsf(bx)-spread)*34)*(1-behind/1.3f)*(1-S(4.5f,4.9f,t)*(1-S(SNAP,HIT+.4f,t)));}
  // water sucked into the inlet, and piling against the snag
  float toX=KERB-x,toZ=DRAIN-.10f-z,rd=sqrtf(toX*toX+toZ*toZ);
  float pull=gutter*bump(rd*2.6f);
  float streak=S(.56f,.82f,n2(atan2f(toZ,toX)*13,rd*16-t*7))*pull;
  float pile=gutter*bump((z-(DRAIN+.02f)+.3f*(x-KERB))*24)*S(5.25f,5.45f,x)*(1-S(SNAP,SNAP+.3f,t))*S(.3f,.75f,n2(x*38,t*6+z*20));
  float wz=z-s.wave-.05f*sinf(x*9), crest=gutter*bump((wz-.16f)*3.2f)*S(8.6f,9.4f,t)*(1-S(11.4f,12.4f,t));
  dy+=crest*.05f*sinf(wz*38); dx+=crest*.03f*(n2(x*30,wz*30-t*8)-.5f);
  float foam=crest*S(.55f,.85f,fb(x*55,run*40,3)+.08f)*.55f+pile*.8f+wake*.55f*S(.3f,.8f,n2(x*60,run*50))+streak*.5f;
  float mX=i+dx*W*1.5f, mY=2*cy-j-1+dy*H*1.1f;
  float sx=rough*W*.20f,sy=rough*H*.80f;
  V spec=m.sample(mX,mY)*.45f;
  for(int n=0;n<5;n++)spec+=m.sample(mX+(n%2?sx:-sx),mY+(n-2.17f)*sy*.5f)*.11f;
  V wide{}; for(int l=0;l<6;l++)wide+=m.sample(mX+sx*(l%2?.8f:-.8f),mY+(l-2.8f)*H*.011f)*(1/6.f);
  spec=mix(spec,wide,.12f+.30f*(1-wet));
  float cosv=v0(j);
  float fres=(.02f+.98f*f5(1-cosv))*.9f+.16f*wet+.05f;
  V base=(V(.008,.016,.024)+amber*(.010f*bump((z-s.bz)*.9f))+blue*.006f)*(.35f+.6f*grain+.8f*grit);
  if(gutter>0)base=mix(base,V(.006,.022,.030),gutter*.6f);
  V c=base*(1-.5f*gutter)+spec*fres;
  // sheen: long broken neon carried on the moving water
  float band=S(.60f,.86f,n2(x*13+.5f*sinf(run*3),run*2.6f))*gutter;
  V hue=mix(aqua,fire,S(.35f,.65f,n2(z*.55f,x*2.2f)));
  c+=hue*(band*.052f*(.5f+n3))+V(.20,.34,.42)*(gutter*powf(n1*n3,5)*.9f);
  c+=amber*(s.sweep*gutter*(.020f+.09f*powf(n3,4)));
  // the whirlpool: a black eye, and three arms of foam that wind inward
  {
   float wx=x-EX,wz=z-EZ,rr=sqrtf(wx*wx+wz*wz*.85f+1e-6f);
   if(rr<.42f){
    float ang=atan2f(wz,wx);
    float wob=n2(x*26+t*2,z*26-t*3);
    float arm=S(.30f,.95f,sinf(3*ang+30*rr+t*11.f+wob*1.6f));
    float fine=S(.55f,1.f,sinf(7*ang+62*rr+t*19.f+wob*3));
    float well=1-S(.06f,.27f,rr);
    c*=1-.93f*well;
    float body=S(.035f,.10f,rr)*(1-S(.19f,.37f,rr));
    c+=mix(V(.55,.66,.72),V(.95,.62,.42),.35f+.4f*s.sweep)*((arm*.62f+fine*.22f)*body*(.55f+.8f*wob));
    c=mix(c,V(0),1-S(.035f,.085f,rr));
    c+=V(.6,.55,.55)*(bump((rr-.088f)*75)*(.20f+.25f*S(.4f,.8f,n2(ang*5-t*9,3))));
   }
  }
  // contact shadow and the boat's own glow in the water
  V lb=V(bx,0,z-s.bz).ry(-s.yaw);
  float shadow=bump(lb.x*5.8f)*bump(lb.z*13)*(1-sat(s.by*7));
  c*=1-.6f*shadow;
  c+=paper*(.016f*bump((dist-.17f)*8));
  c+=V(.50,.66,.72)*foam*(.34f+.3f*s.sweep);
  return c;
 }
 float v0(int j){float v=(j+.5f-cy)/focal;return v/sqrtf(1+v*v);}
 void rain(Buffer &out,const vector<float>&zz,const State &s,float t,float ex,float ey){
  RNG rand{6149};
  auto proj=[&](V p){float d=p.z-s.cz;return V(cx/2+(p.x-ex)*focal/2/d,cy/2-(p.y-ey)*focal/2/d,d);};
  for(int k=0;k<2600;k++){
   float depth=.8f+powf(rand(),1.4f)*18,x=ex+rand(-.45f,.45f)*depth,v=rand(4.2f,8.5f);
   float y=fr(rand()-t*v/6)*6,z=8+depth-fr((8-s.cz)/1.f)*0; z=s.cz+depth;
   V p={x,y,z},end={x+.018f,y+v/34,z};
   V q=proj(p),u=proj(end);
   V hue=V(.17,.11,.15)+amber*(.06f+.20f*s.sweep)*bump((x-BX)*1.2f)+(x<4?fire:aqua)*.025f;
   float gain=rand(.25f,.9f)*(depth<1.6f?.25f:depth<4?.6f:1)*.72f;
   int n=int(fabsf(u.y-q.y))+1; if(n>300)continue;
   for(int i=0;i<n;i++){
    float f=(i+.5f)/n; float X_=mix(q.x,u.x,f),Y_=mix(q.y,u.y,f);
    int a=int(floorf(X_)),b=int(floorf(Y_)); if(a<0||a>=w-1||b<0||b>=h)continue;
    if(zz[b*w+a]<depth)continue;
    V l=hue*(gain*(.3f+.7f*(1-sq(2*f-1)))*.75f);
    out(a,b)+=l*(1-fr(X_)); out(a+1,b)+=l*fr(X_);
   }
  }
 }
 void print(Buffer &b,const vector<float>&zz,const State &s,float ey,int f){
  float focus=s.bz-s.cz;
  Buffer soft=b,far=b; soft.blur(max(1,w/300));soft.blur(max(1,w/300)); far.blur(max(2,w/140));far.blur(max(2,w/140));
  for(int k=0;k<w*h;k++){
   float d=min(zz[k],200.f);
   float coc=fabsf(1/focus-1/d)*focus; 
   float a=S(.16f,.55f,coc),c=S(.50f,.95f,coc);
   b.c[k]=mix(mix(b.c[k],soft.c[k],a),far.c[k],c*.8f);
  }
  b.glow(.17f,max(4,w/60),.27f);b.glow(.20f,max(6,w/18),.22f);b.glow(.12f,max(8,w/6),.17f);
  vector<unsigned char> o(w*h*3);
  for(int y=0;y<h;y++)for(int x=0;x<w;x++){
   int k=x+w*y; float vig=1-.80f*sq(float(x)/w-.5f)-.50f*sq(float(y)/h-.52f);
   V c=b.c[k]*(vig*1.12f);
   float grain=(hash1(k+67307u*f)+hash1(k*13u+9731u*f)-1)*.013f;
   V l=hi(c-V(.0027f),V(0));
   for(int n=0;n<3;n++){float z=l[n]*1.32f;float v=powf(sat(z*(2.47f*z+.085f)/(z*(2.39f*z+.761f)+.201f)),.493f);o[k*3+n]=int(255*sat(v+.011f+grain)+.5f);}
  }
  fwrite(o.data(),1,o.size(),stdout);
 }
};
int main(int argc,char **v){
 if(argc!=5)return 2;
 Night n(atoi(v[1]),atoi(v[2]));
 int first=atoi(v[3]),count=atoi(v[4]);
 for(int i=0;i<count;i++)n.expose(first+i);
}
