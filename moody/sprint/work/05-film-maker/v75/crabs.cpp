// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V75, "Everybody moves up": a big hermit crab is stuck in a teacup and the neighbor will not share. A child drops a
// red bucket, the big crab moves in, and down the line each crab hops into the shell of the one before, until the
// smallest shell is free and somebody smaller comes. The program writes RGB frames `argv[1] x argv[2]` at 30 fps,
// from frame `argv[3]`, `argv[4]` of them.
//
// Shell `j` fits crab `j` (counting from 0), and crab `j` begins one shell to the right of it, in a shell too small:
// shell 0 is the bucket, shell 1 the teacup, shell 6 the one the newcomer gets. Every figure is built at unit size at
// the origin, facing the audience, and then scaled, turned, and set down as one piece by `place`.
//
// Drawn with the clay stage of style 4 of petergpt/cpp-3d-styles (MIT, Copyright (c) 2026 petergpt and contributors),
// which `cutroom codefilm extract 4` puts beside it.

#define main study_main
#include "studio.cpp"
#undef main
#include <initializer_list>
namespace moveup {
using clay::pressed;
float key(float t,std::initializer_list<std::pair<float,float>> m){
  auto a=m.begin();int n=m.size();
  if(t<=a[0].first)return a[0].second;
  for(int i=0;i+1<n;i++)if(t<a[i+1].first)return mix(a[i].second,a[i+1].second,smooth((t-a[i].first)/(a[i+1].first-a[i].first)));
  return a[n-1].second;
}
/// Sizes of the six crabs and of the newcomer.
const float size[7]={1.f,.84f,.72f,.62f,.54f,.47f,.29f};
const V along=norm(V{.60f,0,-.80f});
/// Where place `i` of the line is; place 0 is the bucket's, place 6 the last crab's start.
V spot(int i){
  float d=0;
  for(int k=0;k<i;k++)d+=1.12f*(size[min(k,5)]+size[min(k+1,5)])+.12f;
  return V{-1.25f,0,1.6f}+along*d;
}
const float facing=-.50f;
/// Yaw of a worn shell from its wearer's, and of an empty one in the world: both turned to show their side.
const float aslant=-.80f,lying=.80f;
/// Scale by `k`, turn by `R`, and move to `at` everything built since vertex `from`.
void place(Stage&d,size_t from,V at,const M&R,float k){
  for(size_t i=from;i<d.verts.size();i++){auto&v=d.verts[i];v.p=at+R*(v.p*k);v.n=R*v.n;}
}
const V dark=rgb(0x3a1d1a);
/// A shell of kind `j` about its own center, its opening toward +z.
void shellBody(Stage&d,int j){
  auto disc=[&](float z,float r,V col){d.ell(CLAY,{0,0,z},{r,r,.05f},col,{},30);};
  auto cup=[&](float back,float front,auto radius,auto colour){
    d.loft(CLAY,34,40,[&](float u){return Vertex{{0,0,mix(back,front,u)},colour(u),gray(radius(u))};});
  };
  if(j==0){
    V red=rgb(0xdb2a2a);
    cup(-.62f,.34f,[](float u){return mix(.42f,.66f,u);},[&](float u){return (u>.8f&&u<.9f)?rgb(0xf0503f):red;});
    disc(-.62f,.42f,red*.9f);
    d.ring(CLAY,{0,0,.34f},{},.66f,.065f,rgb(0xf2463c),56,10);
    disc(.33f,.58f,rgb(0x6e1418));
    d.tube(CLAY,30,8,[&](float u){float a=u*pi;return V{.68f*cosf(a),.10f+.78f*sinf(a),.22f-.55f*sinf(a)};},rgb(0xffd23e),.045f);
    for(float x:{-.68f,.68f})pressed(d,{x,.08f,.22f},gray(.10f),rgb(0xffd23e),{},14);
  }else if(j==1){
    V white=rgb(0xf6efe2),blue=rgb(0x2f66b8);
    cup(-.52f,.32f,[](float u){return .60f*powf(sinf((.12f+.88f*u)*pi*.5f),.55f);},[&](float u){return (u>.62f&&u<.74f)||u>.95f?blue:white;});
    disc(-.52f,.24f,white);
    d.ring(CLAY,{0,0,.32f},{},.60f,.04f,blue,56,8);
    disc(.31f,.55f,rgb(0x5b3b2c));
    d.ring(CLAY,{0,.72f,-.04f},ry(pi/2),.22f,.065f,white,28,10);
    for(int i=0;i<7;i++){float a=i*tau/7+.4f;pressed(d,{.56f*cosf(a),.56f*sinf(a),-.06f},gray(.055f),blue,{},8);}
  }else{
    const V body[5]={rgb(0x8a55c0),rgb(0xf4c431),rgb(0x1f9e93),rgb(0xef6f9b),rgb(0x5b86e0)};
    const V rope[5]={rgb(0xd9b6f2),rgb(0xfff0a8),rgb(0x9be8d4),rgb(0xffd0de),rgb(0xf4f6ff)};
    V a=body[j-2],b=rope[j-2];
    if(j==3||j==5){
      // a spire: whorls that shrink as they climb back and up
      for(int i=0;i<7;i++){
        float u=i/6.f,r=.56f*(1-.80f*u);V c{.06f*sinf(i*2.2f),.05f+.52f*u,-.02f-.80f*u};
        pressed(d,c,{r,r,r*.8f},mix(a,b,.25f*(i%2)),{},30);
        d.ring(CLAY,c+V{0,.02f,-.04f},orient({0,.5f,-.8f}),r*.86f,.055f*(1-.6f*u),b,36,8);
      }
    }else{
      pressed(d,{0,0,-.10f},{.50f,.58f,.56f},a,{},40);
      for(float face:{1.f,-1.f})d.loft(CLAY,110,12,[&](float u){
        float t=u*tau*2.4f-.4f,r=.47f*(1-u*.92f);
        V q{face*(.34f+.24f*u),r*sinf(t),-.10f+r*cosf(t)};
        return Vertex{q,mix(b,a,.15f*sinf(u*40)),gray(.095f*(1-.6f*u))};});
      if(j==4)for(int i=0;i<9;i++){float t=i*.42f-.5f;pressed(d,{0,.58f*cosf(t-.3f),-.10f-.56f*sinf(t-.3f)},gray(.085f),b,{},12);}
    }
    d.ring(CLAY,{0,-.02f,.36f},{},.36f,.075f,b,44,10);
    disc(.36f,.34f,a*.35f);
  }
}
/// How far above the sand a shell lying empty has its center, at unit size.
float rest(int j){return j==0?.66f:j==1?.58f:.55f;}
void shell(Stage&d,int j,V at,const M&R,float k){
  size_t from=d.verts.size();
  shellBody(d,j);
  place(d,from,at,R,k);
}
struct Crab{
  V col;
  float crouch=0,walk=0,phase=0,blink=0,wide=0,angry=0,happy=0,sad=0,clawL=0,clawR=0,out=0,lookX=0,lookY=0,tap=0;
};
/// One leg or arm segment with a round joint at its end.
void limb(Stage&d,V a,V b,V c,V col,float r0,float r1){
  d.loft(CLAY,12,10,[&](float u){return Vertex{bez(a,b,c,u),col*(.94f+.1f*u),gray(mix(r0,r1,u))};});
  pressed(d,a,gray(r0*1.08f),col,{},12);pressed(d,c,gray(r1*1.05f),col*1.04f,{},12);
}
void claw(Stage&d,V wrist,float side,float big,float open,V col){
  V c=wrist+V{.0f,.02f,.13f*big};
  pressed(d,c,V{.19f,.17f,.23f}*big,col,{},26);
  pressed(d,c+V{-side*.03f,-.02f,.07f*big},V{.13f,.11f,.14f}*big,col*1.07f,{},18);
  for(float up:{1.f,-1.f}){
    float o=(.05f+.10f*open)*up;
    V a=c+V{0,.07f*up*big,.16f*big},b=a+V{0,(o+.03f*up)*big,.16f*big},e=c+V{-side*.03f,(o)*big*1.3f,.42f*big};
    d.loft(CLAY,12,9,[&](float u){return Vertex{bez(a,b,e,u),mix(col,rgb(0xffe6c2),s(.45f,1,u)),gray(mix(.085f,.022f,u)*big)};});
  }
}
/// The crab itself, standing on the origin and facing +z. Its shell is drawn apart.
void crabBody(Stage&d,const Crab&c){
  V col=c.col,pale=mix(col,rgb(0xffe2bd),.55f);
  float dip=-.14f*c.crouch+.02f*sinf(c.phase*2)*c.walk;
  V lift{0,dip,0};
  // the soft curled tail, seen only out of a shell
  if(c.out>.02f){
    V a=V{0,.42f,.02f}+lift,b=V{0,.62f,-.55f}+lift,e=V{.22f,.10f,-.62f},f=V{.30f,.20f,-.22f};
    d.loft(CLAY,40,16,[&](float u){V q=bez(a,b,e,f,u);return Vertex{mix(a,q,c.out),mix(rgb(0xf7a58f),rgb(0xffc9b4),.5f+.5f*sinf(u*34)),gray(mix(.23f,.05f,u)*(1+.06f*sinf(u*34))*c.out)};});
  }
  pressed(d,V{0,.40f,.14f}+lift,{.36f,.26f,.32f},col,{},36);
  pressed(d,V{0,.33f,.34f}+lift,{.25f,.17f,.17f},pale,{},24);
  // walking legs, two a side, planted wide
  for(float side:{-1.f,1.f})for(int i=0;i<2;i++){
    float ph=c.phase+i*pi+(side>0?pi*.5f:0);
    float up=max(0.f,sinf(ph))*.16f*c.walk,fw=cosf(ph)*.14f*c.walk;
    V hip=V{side*.28f,.34f,.20f-.24f*i}+lift;
    V knee=V{side*(.66f+.06f*i),.50f+up*.6f+dip*.5f,.22f-.42f*i+fw*.5f};
    V foot{side*(.78f+.04f*i),.035f+up,.34f-.60f*i+fw};
    limb(d,hip,mix(hip,knee,.5f)+Y*.14f,knee,col,.10f,.082f);
    limb(d,knee,knee+V{side*.16f,-.08f,0},foot,col*.96f,.082f,.028f);
  }
  // claws: the near one larger, as hermit crabs have it
  for(float side:{-1.f,1.f}){
    float big=side<0?1.22f:.90f,raise=side<0?c.clawL:c.clawR;
    float tap=side<0?c.tap:0;
    V sh=V{side*.30f,.36f,.32f}+lift;
    V elbow=V{side*(.60f+.05f*raise),.24f+.30f*raise,.42f}+lift;
    V wrist=V{side*(.46f+.16f*raise),.19f+.66f*raise,.62f-.10f*raise+.30f*tap}+lift*.6f;
    limb(d,sh,mix(sh,elbow,.5f)+Y*.08f,elbow,col,.11f,.10f);
    limb(d,elbow,mix(elbow,wrist,.5f)+V{side*.08f,0,0},wrist,col,.10f,.10f);
    claw(d,wrist,side,big,sat(.25f+c.angry*.7f+c.happy*.5f*(.5f+.5f*sinf(c.phase*3))),col*1.02f);
  }
  // feelers
  for(float side:{-1.f,1.f}){
    V a=V{side*.08f,.52f,.42f}+lift,b=V{side*.30f,.92f-.30f*c.sad,.70f},e=V{side*(.62f+.03f*sinf(c.phase+side)),.84f-.5f*c.sad,.78f};
    d.tube(CLAY,18,6,[&](float u){return bez(a,b,e,u);},col*.85f,.022f,.009f);
  }
  // eyes on stalks
  for(float side:{-1.f,1.f}){
    V base=V{side*.13f,.56f,.30f}+lift;
    V end=V{side*(.20f+.02f*c.sad),.98f+.08f*c.wide-.14f*c.sad-.06f*c.crouch,.40f}+V{c.lookX*.08f,0,0}+lift*.5f;
    limb(d,base,mix(base,end,.5f)+V{-side*.03f,0,.04f},end,col,.075f,.06f);
    float R=.165f*(1+.14f*c.wide);
    V e=end+V{0,.07f,.02f};
    if(c.happy>.5f){
      pressed(d,e,gray(R*.94f),col,{},24);
      d.tube(CLAY,14,7,[&](float u){float q=u*2-1;return e+V{q*.11f,.03f-.085f*q*q,R*.96f};},dark,.028f);
      continue;
    }
    if(c.blink>.5f){
      pressed(d,e,gray(R*.95f),col,{},24);
      d.tube(CLAY,14,7,[&](float u){float q=u*2-1;return e+V{q*.12f,-.02f+.035f*q*q,R*.96f};},dark,.024f);
    }else{
      d.ell(GLAZE,e,gray(R),rgb(0xfffaf0),{},28);
      V g=norm(V{c.lookX*.55f,c.lookY*.55f,1});
      d.ell(GLAZE,e+g*(R*.80f),gray(.085f*(1-.22f*c.wide)),rgb(0x1c1014),{},18);
      d.ell(BRIGHT,e+g*(R*1.36f)+V{-.028f,.034f,0},gray(.022f),rgb(0xffffff),{},8);
    }
    // lids slant in for anger and out for sorrow
    float slant=c.angry*.95f-c.sad*.75f;
    if(c.angry>.05f||c.sad>.05f){
      float lid=max(c.angry,c.sad);
      d.tube(CLAY,14,8,[&](float u){float q=u*2-1;return e+V{q*R*1.05f,R*(.92f-.55f*lid)+q*side*slant*R*.55f,R*.82f-.04f*q*q};},col*.95f,.042f);
    }
  }
  // mouth
  float curve=.07f*c.happy-.06f*max(c.sad,c.angry)+.025f;
  d.tube(CLAY,14,6,[&](float u){float q=u*2-1;return V{q*.11f,.31f+curve*(q*q-.5f),.505f}+lift;},dark,.018f);
  if(c.wide>.5f)pressed(d,V{0,.29f,.505f}+lift,{.055f,.06f,.03f},dark,{},12);
}
const V skin[7]={rgb(0xf08a2c),rgb(0xe9553f),rgb(0xf2a93a),rgb(0xe8704a),rgb(0xf59a48),rgb(0xe96a52),rgb(0xf4412e)};
/// Where a worn shell's center sits, in the wearer's own unit space.
const V saddle{0,.66f,-.50f};
M worn(float yaw,float lean){return ry(yaw+aslant)*rx(-.22f+lean);}
void puff(Stage&d,V at,float u,float k,int seed){
  if(u<0||u>.7f)return;
  for(int i=0;i<16;i++){int h=i*7+seed;float a=i*tau/16+rnd(h);
    V q=at+V{cosf(a)*(.4f+1.3f*u)*k,(.05f+.9f*u*rnd(h+1)-1.3f*u*u)*k,sinf(a)*(.3f+1.0f*u)*k};q.y=max(q.y,.02f);
    pressed(d,q,gray((.05f+.04f*rnd(h+2))*k*(1-s(.4f,.7f,u))),rgb(0xf0d29c),{},8);}
}
/// A child's hand and striped sleeve coming down from above, letting go.
void hand(Stage&d,V at,float open){
  V flesh=rgb(0xd99a72);
  pressed(d,at+V{0,.24f,0},{.27f,.30f,.17f},flesh,{},28);
  for(int i=0;i<4;i++){
    float x=-.19f+i*.125f;
    V a=at+V{x,.10f,.03f},b=a+V{x*.5f*open,-.20f,.13f},c=a+V{x*.9f*open,-.34f+.10f*(i==3),.06f-.10f*(1-open)};
    d.tube(CLAY,12,9,[&](float u){return bez(a,b,c,u);},flesh*1.02f,.068f,.052f);
    pressed(d,c,gray(.054f),flesh,{},10);
  }
  V a=at+V{-.22f,.28f,.05f},b=a+V{-.20f-.12f*open,-.08f,.14f},c=a+V{-.17f-.16f*open,-.30f,.16f};
  d.tube(CLAY,12,9,[&](float u){return bez(a,b,c,u);},flesh,.092f,.064f);
  pressed(d,c,gray(.066f),flesh,{},10);
  V w=at+V{0,.45f,0},e=at+V{.75f,2.9f,-.5f};
  d.loft(CLAY,10,16,[&](float u){return Vertex{mix(w,w+(e-w)*.16f,u),flesh,gray(.17f+.02f*u)};});
  d.loft(CLAY,40,20,[&](float u){V p=mix(w+(e-w)*.15f,e,u);return Vertex{p,(int(u*11)%2)?rgb(0xf7efe0):rgb(0x2c8fd6),gray(.235f+.1f*u)};});
}
void beach(Stage&d,float t){
  d.grid(CLAY,150,150,[&](float a,float b){
    V p{(a-.5f)*34,0,8-b*22};
    p.y=-.06f+.035f*noise(p*1.3f)+.012f*sinf(p.x*5+p.z*9+3*noise(p*.6f));
    float wet=s(-7.6f,-9.4f,p.z);p.y-=.35f*s(-9.6f,-12,p.z);
    V col=mix(rgb(0xeccb8f),rgb(0xf6dcA6),.5f+.5f*noise(p*.9f));col=mix(col,rgb(0xb98f62),wet);
    return Vertex{p,col,p*.9f};});
  // sea, its foam line breathing on the sand
  d.grid(CLAY,120,40,[&](float a,float b){
    V p{(a-.5f)*80,0,-9.3f-b*45};
    p.y=-.11f+.07f*sinf(p.x*.9f+p.z*1.7f+t*2.2f)+.03f*sinf(p.x*2.3f-t*3);
    return Vertex{p,mix(rgb(0x2fb3b8),rgb(0x1c6fa8),sat(b*2.2f)),p*.4f};});
  for(int row=0;row<3;row++){
    float z=-9.35f-row*3.6f+.45f*sinf(t*1.3f+row*2);
    for(int i=0;i<70;i++){float x=-21+i*.6f+.3f*noise(V{i*.7f,float(row),t*.3f});
      float r=.5f+.5f*noise(V{i*.45f,row*3.f,t*.6f});
      if(row&&r<.55f)continue;
      pressed(d,{x,-.03f+.03f*r,z+.25f*sinf(i*.55f+t)},{.38f,.05f+.05f*r,.11f+.08f*r},rgb(0xfff8ee),{},10);}
  }
  // the sky, as a wall of its own: the stage's own backdrop has coarse noise that shows as stripes
  d.grid(BRIGHT,2,30,[&](float a,float b){
    V p{(a-.5f)*220,-6+70*b*b,-58};
    return Vertex{p,mix(rgb(0xfbe9c4),rgb(0x4f9fdc),s(-1.f,15.f,p.y)),p};});
  // headland and clouds
  pressed(d,{-13,-.8f,-34},{8,4.6f,3},rgb(0x6fa870),{},40);
  pressed(d,{-9.5f,-1.2f,-32},{5,2.8f,2},rgb(0x8dbb72),{},30);
  for(int i=0;i<3;i++){V c{-6.5f+i*7.5f+.12f*t,6.2f+1.4f*(i%2),-40};
    for(int j=-2;j<=2;j++)pressed(d,c+V{j*.95f,.45f*(1-abs(j)*.45f),0},V{1.2f,.95f,.8f}*(1-abs(j)*.18f),rgb(0xfff6ea),{},20);}
  // a sandcastle with its flag
  V k{-2.6f,0,-7.6f};
  auto tower=[&](V at,float r,float h){
    d.loft(CLAY,8,24,[&](float u){return Vertex{at+Y*(h*u),rgb(0xe2bb7c),gray(r*(1-.16f*u))};});
    for(int i=0;i<7;i++){float a=i*tau/7;pressed(d,at+V{cosf(a)*r*.7f,h,sinf(a)*r*.7f},{.11f,.14f,.11f},rgb(0xe7c386),{},8);}
  };
  tower(k,.72f,1.0f);tower(k+V{-.85f,0,.25f},.34f,.72f);tower(k+V{.85f,0,.25f},.34f,.62f);tower(k+V{0,1.0f,0},.33f,.55f);
  d.bar(CLAY,k+Y*1.5f,k+Y*2.55f,.025f,rgb(0x8a5a34));
  d.grid(CLAY,16,4,[&](float a,float b){V p=k+V{a*.7f,2.52f-.34f*b+.17f*a*(2*b-1)*.9f,.07f*sinf(a*7-t*6)*a};return Vertex{p,rgb(0xe8453c),p};});
  // grass on the left, a starfish, pebbles, little shells
  for(int i=0;i<70;i++){int h=i*17+5;V b{-5.2f+2.0f*rnd(h),-.05f,-3.2f-4.5f*rnd(h+1)};
    float ht=.6f+.9f*rnd(h+2),sway=.14f*sinf(t*1.8f+i);
    d.tube(CLAY,8,6,[&](float u){return b+V{(bipolar(h+3)*.45f+sway)*u*u,ht*u,0};},mix(rgb(0x4e8f4a),rgb(0x9bbd5a),rnd(h+4)),.035f,.006f);}
  V star{-2.35f,.03f,1.9f};
  for(int i=0;i<5;i++){float a=i*tau/5+.35f;V e=star+V{cosf(a)*.42f,0,sinf(a)*.42f};
    d.tube(CLAY,10,10,[&](float u){return mix(star,e,u)+Y*(.02f*sinf(pi*u));},rgb(0xf0643c),.12f,.035f);
    for(int j=1;j<4;j++)pressed(d,mix(star,e,j/4.f)+Y*(.11f-.018f*j),gray(.022f),rgb(0xffc39a),{},6);}
  for(int i=0;i<130;i++){int h=i*29+11;V p{bipolar(h)*6.5f,0,3.6f-11*rnd(h+1)};
    float r=.025f+.075f*sq(rnd(h+2));
    V col=i%9==0?rgb(0xfff1e2):i%13==0?rgb(0xf29c8c):mix(rgb(0xb59a80),rgb(0xd8b992),rnd(h+3));
    pressed(d,p,{r*1.3f,r*.55f,r},col,ry(rnd(h+4)*tau),8);}
}
const float hops[6]={5.0f,7.5f,8.9f,10.3f,11.7f,13.1f};
/// The story at second `t`.
void act(Stage&d,float t){
  V F{sinf(facing),0,cosf(facing)};
  // shell j lies at place j once its first wearer (crab j-1) has left it, until crab j lands in it
  for(int j=0;j<7;j++){
    float k=size[j];
    bool taken=j<6&&t>=hops[j]+(j?.80f:1.05f);
    bool newcomer=j==6&&t>=16.95f;
    bool carried=j>=1&&t<hops[j-1]+.22f;
    if(taken||newcomer||carried)continue;
    V at=spot(j)+F*(-.50f*k)+Y*(rest(j)*k);
    if(j==0){
      float fall=sq(sat((t-2.95f)/.42f));
      float bounce=t>3.37f?.34f*abs(sinf((t-3.37f)*9))*expf(-(t-3.37f)*5):0;
      // the hand lowers it into the picture from far above, so nothing appears from nowhere
      float held=mix(7.5f,2.35f,s(2.15f,2.85f,t));
      at.y=mix(held,at.y,fall)+bounce;
      float tilt=.25f*(1-fall)+(t>3.37f?.22f*expf(-(t-3.37f)*4)*sinf((t-3.37f)*17):0);
      shell(d,0,at,ry(lying)*rz(tilt),k);
      if(t<3.55f){
        float go=s(3.0f,3.5f,t);
        V grip=at+V{0,.95f*k-.05f,-.1f};
        if(t>2.95f)grip=V{at.x,2.35f+.90f+4.0f*go,at.z-.1f};
        hand(d,grip,s(2.9f,3.05f,t));
      }
      puff(d,spot(0),t-3.37f,1.1f,5);
      continue;
    }
    // just left: it rocks and settles
    float u=t-(hops[j-1]+.22f);
    float rock=.20f*expf(-u*4)*sinf(u*15);
    shell(d,j,at,ry(lying)*rz(rock),k);
  }
  // the six crabs
  for(int i=0;i<6;i++){
    float k=size[i],h=hops[i];
    float dur=i?1.f:1.3f;
    float go=sat((t-h-.22f)/(dur-.42f));
    bool moved=t>=h+(i?.80f:1.05f);
    V from=spot(i+1),to=spot(i);
    Crab c;c.col=skin[i];
    c.phase=t*5+i*1.7f;
    c.blink=max(pulse(.0f,.06f,.10f,.16f,frac((t+i*.9f)/2.9f)*2.9f),0.f);
    V at=mix(from,to,smooth(go));
    at.y=(i?1.05f:.85f)*k*sinf(pi*go);
    float yaw=facing,lean=0;
    bool leaving=t>=h-.35f&&t<h+.22f;
    c.crouch=pulse(h-.3f,h-.05f,h+.12f,h+.3f,t)+pulse(h+dur-.25f,h+dur-.15f,h+dur-.1f,h+dur+.12f,t);
    c.out=moved?0:s(h-.05f,h+.3f,t);
    if(go>0&&go<1){c.walk=1;c.phase=t*22;c.wide=1;c.clawL=.5f;c.clawR=.6f;c.out=1;}
    // before the move: cramped; after: pleased, then a settled breath
    if(t<h){c.lookX=-.5f;}
    if(moved){
      float u=t-h-dur+.2f;
      c.happy=(u>0&&u<.9f)?1:0;
      c.clawL=c.clawR=0;
      c.clawR=pulse(0,.2f,.5f,.8f,u)*.85f;
      lean=-.07f*expf(-u*3)*sinf(u*14);
      if(t>=17.6f){
        float w=t-17.6f-i*.22f;w=w>0?fmodf(w,2.6f):0;
        c.clawR=pulse(0,.25f,.55f,.85f,w);c.happy=pulse(0,.2f,.6f,.8f,w)>.5f?1:0;
      }
      if(i&&t>hops[i]+1.2f&&t<17.f)c.lookX=.45f;
    }
    // everybody watches what is going on
    if(!moved&&i>0&&t>3.2f&&t<h){c.wide=pulse(3.3f,3.5f,4.2f,4.6f,t);c.sad*=1-pulse(3.3f,3.5f,h-.5f,h,t);c.lookX=-.7f;}
    if(i==0){
      if(t<1.25f){
        // shoving itself into a cup far too small
        float shove=sinf(t*13);
        c.crouch=.5f+.5f*shove;lean=.10f*shove;c.blink=shove>.1f?1:0;c.angry=.55f;c.clawL=.25f+.2f*shove;c.clawR=.3f-.2f*shove;
        c.walk=.8f;c.phase=t*16;c.lookX=0;
      }else if(t<2.4f){
        c.lookX=.95f;yaw=mix(facing,.45f,s(1.25f,1.55f,t));
        c.wide=pulse(1.25f,1.4f,1.6f,1.75f,t)*.5f;
        c.tap=0;c.clawL=0;
        c.clawR=key(t,{{1.45f,0},{1.7f,.75f},{1.82f,.45f},{1.95f,.8f},{2.1f,.5f},{2.4f,0}});
      }else if(t<3.3f){
        yaw=mix(.45f,facing,s(2.55f,2.9f,t));
        c.sad=s(2.4f,2.6f,t)*s(3.1f,2.9f,t);c.lookX=key(t,{{2.4f,.8f},{2.75f,-.2f}});c.lookY=s(2.8f,3.0f,t);
      }else if(t<h){
        c.wide=1-s(4.2f,4.5f,t);c.lookX=-.6f;c.lookY=key(t,{{3.3f,.6f},{3.6f,0}});
        c.happy=t>4.4f&&t<4.9f?1:0;c.clawL=c.clawR=pulse(4.35f,4.55f,4.75f,4.95f,t)*.8f;
      }
    }
    if(i==1&&t>1.75f&&t<3.0f){
      // the neighbor will not share
      float a=pulse(1.8f,2.0f,2.75f,3.0f,t);
      c.angry=a;c.sad=0;c.lookX=-.8f*a;yaw=mix(facing,-1.0f,a);
      c.clawL=a*(.75f+.25f*sinf(t*24));c.clawR=a*.3f;lean=.14f*a;
      at=at+along*(-.28f*a*k);
    }
    if(i==0&&t>2.1f&&t<2.7f)lean=-.2f*pulse(2.1f,2.25f,2.45f,2.7f,t);
    // the wearer's shell: the one it starts in, then the one it lands in
    size_t first=d.verts.size();
    crabBody(d,c);
    place(d,first,at,ry(yaw)*rx(lean*.6f),k);
    if(!moved){
      if(t<h+.22f){
        int j=i+1;float sk=size[j];
        // too small: it rides high and crooked
        V off=ry(yaw)*(saddle*k+V{0,-.02f*k,.10f*k});
        float tip=(i==0&&t<1.25f)?.16f*sinf(t*13-1.2f):.03f*sinf(t*2.3f+i);
        shell(d,j,at+off,worn(yaw,lean+tip),sk);
      }
    }else{
      int j=i;
      float u=t-(h+(i?.80f:1.05f));
      float up=s(0,.22f,u);
      V down=to+F*(-.50f*k)+Y*(rest(j)*k);
      V on=at+ry(yaw)*(saddle*k);
      V p=mix(down,on,up);p.y+=.20f*k*sinf(pi*sat(u/.35f));
      float wob=.14f*expf(-u*4)*sinf(u*16);
      shell(d,j,p,ry(mix(lying,yaw+aslant,up))*rx((-.22f+lean)*up)*rz(wob),size[j]);
    }
    if(t>h+dur-.25f)puff(d,to,t-(h+dur-.22f),.75f*k,31+i);
    (void)leaving;
  }
  // somebody smaller
  if(t>=15.5f){
    float k=size[6];
    Crab c;c.col=skin[6];c.phase=t*7;c.blink=max(pulse(16.25f,16.3f,16.34f,16.4f,t),pulse(16.45f,16.5f,16.54f,16.6f,t));
    V home=spot(6),start=home+V{.95f,0,.55f};
    float walk=s(15.5f,16.35f,t),hop=sat((t-16.6f)/.35f);
    V mouth=home+V{.20f,0,.28f};
    V at=mix(start,mouth,walk);
    at=mix(at,home,smooth(hop));at.y=.45f*sinf(pi*hop);
    c.walk=walk<1?1:0;c.out=t<16.95f?1:0;c.wide=pulse(16.2f,16.35f,16.55f,16.7f,t);
    c.lookX=t<16.6f?-.6f:0;
    c.happy=t>17.05f&&t<17.9f?1:0;
    float w=t>17.9f?fmodf(t-17.9f,1.3f):0;
    c.clawR=pulse(0,.2f,.45f,.7f,w);c.clawL=t>17.05f&&t<17.9f?.6f:0;
    float yaw=mix(-1.25f,facing,s(16.3f,16.7f,t));
    size_t first=d.verts.size();
    crabBody(d,c);
    place(d,first,at,ry(yaw),k);
    if(t>=16.95f){
      float u=t-16.95f;
      V on=at+ry(yaw)*(saddle*k);
      V p=mix(home+F*(-.50f*k)+Y*(rest(6)*k),on,s(0,.2f,u));
      shell(d,6,p,ry(mix(lying,yaw+aslant,s(0,.2f,u)))*rx(-.22f*s(0,.2f,u))*rz(.18f*expf(-u*4)*sinf(u*17)),k);
      puff(d,home,u,.4f,77);
    }
  }
}
/// One camera station: the second, what is looked at, how wide, and how high the eye stands.
struct Shot{float t;V at;float width,lift,side=.15f;};
V mid(int i){return mix(spot(i),spot(i+1),.5f);}
void camera(Stage&d,float t){
  auto frameOf=[&](int i,float time){
    float k=size[i];V m=mix(spot(i),spot(i+1),.52f);
    return Shot{time,m+Y*(.62f*k),3.0f*k+.55f,1.9f};
  };
  vector<Shot> shots={
    {0.f,spot(1)+Y*.72f+V{-.12f,0,0},2.65f,1.7f},
    {1.2f,spot(1)+Y*.74f+V{-.05f,0,0},2.75f,1.7f},
    {1.75f,mid(1)+Y*.70f,3.25f,1.8f},
    {2.5f,mid(1)+Y*.70f,3.3f,1.8f},
    {3.05f,mix(spot(0),spot(1),.45f)+Y*1.15f,3.75f,1.8f},
    {3.6f,mix(spot(0),spot(1),.45f)+Y*.80f,3.55f,1.9f},
    {5.0f,mix(spot(0),spot(1),.45f)+Y*.75f,3.5f,1.9f},
    {6.3f,spot(0)+Y*.82f+V{.12f,0,0},3.0f,1.8f},
    {6.75f,spot(0)+Y*.82f+V{.14f,0,0},3.0f,1.8f},
    frameOf(1,7.45f),frameOf(1,8.55f),frameOf(2,9.0f),frameOf(2,9.95f),frameOf(3,10.4f),frameOf(3,11.35f),
    frameOf(4,11.8f),frameOf(4,12.75f),frameOf(5,13.2f),frameOf(5,14.3f),
    {15.1f,spot(6)+Y*.26f+V{.12f,0,0},1.30f,1.9f},
    {16.0f,spot(6)+Y*.26f+V{.16f,0,0},1.30f,1.9f},
    {17.3f,spot(6)+Y*.28f+V{-.02f,0,0},1.12f,1.8f},
    {17.6f,spot(6)+Y*.28f+V{-.02f,0,0},1.14f,1.8f},
    {19.5f,mix(spot(0),spot(6),.40f)+Y*.35f+V{-.25f,0,0},5.2f,5.2f,-4.6f},
    {25.0f,mix(spot(0),spot(6),.40f)+Y*.35f+V{-.25f,0,0},4.9f,4.8f,-4.1f},
  };
  size_t n=1;while(n+1<shots.size()&&t>shots[n].t)n++;
  Shot a=shots[n-1],b=shots[n];
  float u=smooth((t-a.t)/(b.t-a.t));
  float side=mix(a.side,b.side,u);
  V at=mix(a.at,b.at,u);float width=mix(a.width,b.width,u),lift=mix(a.lift,b.lift,u);
  float shake=t>3.37f?.05f*expf(-(t-3.37f)*9)*sinf((t-3.37f)*55):0;
  at.y+=shake;
  d.view(at+V{side,lift,10.f},at,width,at,20.f);
  d.sun({-.65f,1.0f,.7f},at,width<4?8.f:15.f);
}
}
int main(int argc,char**argv){
  if(argc!=5)return 2;
  Stage d('a',atoi(argv[1]),atoi(argv[2]));
  for(int i=atoi(argv[3]),n=i+atoi(argv[4]);i<n;i++){
    float t=i/30.f;
    d.frame=i;d.verts.clear();d.faces.clear();
    moveup::camera(d,t);
    d.key={1.12f,.95f,.76f};d.edge={.85f,.6f,.36f};d.ground=rgb(0xc09a68);d.sky=rgb(0xa8d4f4);
    d.ambient=.31f;d.fill=.14f;d.softness=.09f;
    d.fogColour=rgb(0xcfe6ea);d.fogAmount=.42f;d.fogStart=3.f;d.fogEnd=40.f;
    d.zenith=rgb(0x4f9fdc);d.horizon=rgb(0xfbe7bd);
    d.vignette=.38f;d.exposure=1.02f;d.bloom=.03f;d.keep=.7f;d.grain=1.2f;
    moveup::beach(d,t);moveup::act(d,t);
    d.raster<true>();d.raster<false>();d.resolve();d.print();
  }
}
