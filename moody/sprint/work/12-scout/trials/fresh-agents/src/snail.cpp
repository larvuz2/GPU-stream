// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// Drawn with the code of style 4 of petergpt/cpp-3d-styles (MIT, Copyright (c) 2026 petergpt and contributors),
// which `cutroom codefilm extract 4` puts beside it; some of its drawing calls are repeated here.

#define main study_main
#include "studio.cpp"
#undef main
#include <initializer_list>
namespace snail {
using clay::pressed;
float key(float t, std::initializer_list<std::pair<float,float>> m){
  auto a=m.begin(); int n=m.size();
  if(t<=a[0].first)return a[0].second;
  for(int i=0;i+1<n;i++)if(t<a[i+1].first)return mix(a[i].second,a[i+1].second,smooth((t-a[i].first)/(a[i+1].first-a[i].first)));
  return a[n-1].second;
}
const V skin=rgb(0xf3b766),skin2=rgb(0xffd99a),shellA=rgb(0x8a62b8),shellB=rgb(0xc9a3e6),red=rgb(0xe42a30),leafc=rgb(0x4f9a45),stemc=rgb(0x6da83c);
struct Stem{ V a,b,c,e; V at(float u)const{return bez(a,b,c,e,u);} };
Stem stemAt(float bend){
  return {{.85f,-.05f,-.12f},
    mix(V{1.15f,2.2f,-.12f},V{1.02f,1.25f,-.12f},bend),
    mix(V{.35f,4.35f,-.08f},V{-.05f,2.0f,-.08f},bend),
    mix(V{-.7f,3.65f,0},V{-.98f,.98f,.05f},bend)};
}
// Path the foot climbs: ground coming from the right (d<0), then up the stem.
V path(const Stem&s,float d){
  if(d<0)return {.85f-d,.02f,0};
  V prev=s.at(0);float acc=0;
  for(int i=1;i<=80;i++){V p=s.at(i/80.f);float l=len(p-prev);if(acc+l>=d){V q=mix(prev,p,(d-acc)/max(l,1e-5f));q.z=0;return q;}acc+=l;prev=p;}
  return prev;
}
void berry(Stage&d,V c,float bite,float swing){
  M R=rz(swing);
  V biteDir=norm({.95f,.15f,.35f});
  d.globe(CLAY,56,44,[&](V q,float u,float v){
    float w=.40f*(1+.22f*q.y-.10f*q.y*q.y);
    V local{q.x*w,q.y*.46f,q.z*w};
    float hit=s(.70f,.84f,dot(q,biteDir)+.025f*sinf(q.y*22+q.z*19))*bite;
    local=local*(1-.40f*hit);
    V col=mix(red,rgb(0xffb9a8),sat(hit*1.4f));
    return Vertex{c+R*local,col*(1+.04f*noise(local*9)),local*1.3f};});
  for(int i=0;i<46;i++){
    float y=1-2*(i+.5f)/46;if(y>.78f)continue;float a=i*2.399963f,r=sqrtf(1-y*y);
    V q{r*cosf(a),y,r*sinf(a)};if(bite>.3f&&dot(q,biteDir)>.70f)continue;
    float w=.40f*(1+.22f*y-.10f*y*y);
    d.ell(GLAZE,c+R*V{q.x*w*1.005f,y*.462f,q.z*w*1.005f},{.022f,.03f,.022f},rgb(0xffdb6a),R,8);
  }
  for(int i=0;i<7;i++){
    float a=tau*i/7+.3f;V dir{cosf(a),0,sinf(a)};
    d.loft(CLAY,12,8,[&](float u){V p=c+R*(V{0,.45f,0}+dir*(.36f*u)+Y*(.07f*sinf(pi*u)-.12f*u*u));
      return Vertex{p,leafc*(.9f+.2f*u),gray(.085f*sinf(pi*(.12f+.86f*u)))};});
  }
}
void leaf(Stage&d,V base,V tip,float w,V col){
  V mid=mix(base,tip,.5f)+Y*.35f;V side=norm(cross(tip-base,Z));
  d.grid(CLAY,14,24,[&](float a,float b){float q=a*2-1;
    V p=bez(base,mid,tip,b)+side*(q*w*powf(max(0.f,sinf(pi*b)),.7f)*(1+.07f*sinf(b*38)*abs(q)))+Z*(.09f*abs(q)-.04f*bell(q*9));
    return Vertex{p,col*(.9f+.14f*abs(q)+.18f*bell(q*9)),p*.8f};});
}
void set(Stage&d,float t){
  // table-top soil and grass
  d.grid(CLAY,90,60,[&](float a,float b){V p{(a-.5f)*13,0,b*9-6.5f};p.y=-.05f+.045f*noise(p*1.7f)-.9f*s(1.3f,2.5f,p.z);
    V col=mix(rgb(0x86b045),rgb(0x6a9638),.5f+.5f*noise(p*1.3f));return Vertex{p,col,p*.7f};});
  pressed(d,{-2.3f,-.2f,-4.6f},{3.f,2.0f,1.f},rgb(0x7fb367),{},40);
  pressed(d,{2.4f,-.3f,-5.2f},{3.2f,2.9f,1.f},rgb(0x5f9c72),{},40);
  for(int i=0;i<3;i++){V c{-1.4f+i*1.3f,3.9f+.55f*(i%2),-5.f};
    for(int j=-1;j<=1;j++)if(i!=1)pressed(d,c+V{j*.36f+.05f*t,j==0?.13f:0,0},{.42f,.3f,.2f},rgb(0xfff2e0),{},18);}
  leaf(d,{1.2f,0,-.3f},{2.5f,1.1f,-.5f},.45f,leafc);
  leaf(d,{1.15f,0,-.4f},{.1f,1.5f,-1.6f},.55f,rgb(0x3f8340));
  leaf(d,{-2.0f,-.05f,-1.4f},{-1.1f,1.15f,-1.8f},.5f,rgb(0x5aa04a));
  for(int i=0;i<34;i++){int h=i*31+7;float x=bipolar(h)*2.6f,z=(i%3==0)?.75f+.5f*rnd(h+1):-.7f-2.6f*rnd(h+1);
    V b{x,-.05f,z};float ht=.16f+.3f*rnd(h+2);
    d.tube(CLAY,6,7,[&](float u){return b+V{.12f*bipolar(h+3)*u*u,ht*u,0};},rgb(0x74a83c),.035f,.008f);
    if(i%7==1){V top=b+V{.12f*bipolar(h+3),ht+.02f,0};for(int k=0;k<5;k++){float a=k*tau/5;pressed(d,top+V{.07f*cosf(a),.07f*sinf(a),0},gray(.052f),rgb(0xfff4dc),{},10);}
      pressed(d,top+Z*.05f,gray(.045f),rgb(0xffc234),{},10);}
  }
  for(int i=0;i<12;i++){int h=i*13+3;pressed(d,{bipolar(h)*2.2f,-.02f,.5f+.8f*rnd(h+1)},{.09f+.07f*rnd(h+2),.06f,.09f},rgb(0xc7a47c),{},12);}
}
void act(Stage&d,float t){
  float climb=key(t,{{3.8f,-.3f},{4.1f,.7f},{4.7f,1.55f},{5.55f,2.35f}});
  float bend=key(t,{{4.15f,0},{4.6f,.16f},{5.05f,.45f},{5.55f,1.07f},{5.75f,.95f},{5.95f,1.f}});
  Stem st=stemAt(bend);
  d.tube(CLAY,48,10,[&](float u){return st.at(u);},stemc,.085f,.055f);
  V tip=st.at(1);
  float swing=.07f*sinf(t*2.6f)+key(t,{{5.5f,0},{5.7f,.22f},{5.9f,-.12f},{6.15f,0}});
  V bc=tip+V{-.04f,-.55f,.12f};bc.y=max(bc.y,.42f);
  d.tube(CLAY,10,8,[&](float u){return bez(tip,tip+V{-.14f,.02f,.06f},bc+V{0,.45f,0},u);},stemc,.045f,.035f);
  float bite=key(t,{{6.22f,0},{6.3f,1}});
  berry(d,bc,bite,swing);

  float yaw=t<3.5f?0:t<3.6f?.55f:t<3.7f?2.6f:pi;
  float hop=.22f*pulse(3.42f,3.58f,3.62f,3.8f,t);
  float ax=key(t,{{0,-.98f},{1.0f,-.7f},{2.75f,-.7f},{3.5f,.95f},{3.8f,1.15f}});
  bool onPath=t>=3.85f;
  V F{cosf(yaw),0,sinf(yaw)};
  // foot point and up direction at an offset along the body
  auto frame=[&](float o,V&p,V&N){
    if(!onPath){p=V{ax,.02f+hop,0}+F*o;N=Y;return;}
    float e=.42f;V a=path(st,climb+o-e),b=path(st,climb+o+e),c=path(st,climb+o);
    V T=norm(b-a);N={T.y,-T.x,0};p=(a+c+b)/3+N*(.07f*s(-.2f,.3f,climb+o))+Z*.04f;
  };
  float gait=(t<1.0f||(t>2.75f&&t<5.55f))?sinf(t*13):0;
  float reach=key(t,{{1.15f,0},{1.55f,.8f},{1.75f,.72f},{2.05f,1.f},{2.25f,.95f},{2.45f,-.28f},{2.65f,0}});
  float tall=sat(reach),flop=sat(-reach*3.5f);
  float stretch=1+.06f*gait-.06f*tall+.1f*flop;
  auto body=[&](float u){V p,N;frame(mix(-.82f,.46f,u)*stretch,p,N);
    float r=(.055f+.17f*powf(sinf(pi*(.08f+.74f*u)),.8f))*(1-.12f*flop);
    return Vertex{p+N*(r*.8f),mix(skin,skin2,.2f*u),gray(r)};};
  d.loft(CLAY,56,18,body);
  for(float u:{0.f,1.f}){Vertex e=body(u);pressed(d,e.p,gray(e.uv.x*.99f),e.col,{},18);}
  V fp,fN,sp,sN;frame(.4f*stretch,fp,fN);frame((onPath?-.36f:-.2f)*stretch,sp,sN);
  V fwd=norm(V{-fN.y,fN.x,0}); if(!onPath)fwd=F;
  // shell: a coiled clay rope on a domed core
  float sq_=1-.1f*flop+.03f*gait;
  V sc=sp+sN*(.60f*sq_)-Z*.08f+fwd*(.04f*tall);
  V side=norm(cross(fwd,sN));if(side.z<0)side=-side;
  M SR{fwd,sN,side};
  pressed(d,sc,{.52f,.52f*sq_,.30f},shellA,SR,44);
  for(float face:{1.f,-1.f})d.loft(CLAY,120,12,[&](float u){
    float a=u*tau*2.6f-.6f,r=.46f*(1-u*.93f);
    V p=sc+fwd*(r*cosf(a))+sN*(r*sinf(a)*sq_)+side*(face*(.19f+.19f*u));
    return Vertex{p,mix(shellB,rgb(0xf3d6ef),u),gray(.085f*(1-.65f*u))};});
  // neck and head
  float eat=key(t,{{5.4f,0},{6.15f,1}});
  float nod=key(t,{{6.2f,0},{6.34f,1},{6.5f,0},{6.68f,.7f},{6.84f,0}});
  float droop=key(t,{{2.3f,0},{2.55f,1},{2.8f,.8f},{3.05f,0}});
  V head=fp+fN*(.62f-(onPath?.08f:0.f)+.95f*tall-.28f*droop-.3f*flop+.04f*sinf(t*3.1f))+fwd*(.24f-.18f*tall+.16f*flop+(onPath?.16f:0.f))+Z*(onPath?.14f:0.f);
  V mouthAt=bc+V{.56f,.02f,.30f};
  head=mix(head,mouthAt-V{.08f*nod,0,0},eat);
  V neck0=fp+fN*.19f;
  pressed(d,neck0,gray(.215f),mix(skin,skin2,.1f),{},24);
  V ctrl=mix(neck0,head,.4f)+fN*.22f+fwd*.12f*(1-eat)+Y*(.3f*eat);
  d.loft(CLAY,30,16,[&](float u){return Vertex{bez(neck0,ctrl,head,u),mix(skin,skin2,.3f*u),gray(mix(.21f,.17f,u))};});
  V face=norm(mix(fwd,V{-.45f,-.05f,.9f},eat));
  pressed(d,head,{.25f,.23f,.23f},skin2,{},34);
  float happy=s(6.35f,6.5f,t);
  float blink=max({pulse(.55f,.6f,.66f,.72f,t),pulse(2.55f,2.65f,2.9f,3.0f,t)*.7f,pulse(3.02f,3.06f,3.1f,3.15f,t)});
  // cheeks and mouth on the camera side
  pressed(d,head+face*.08f+V{0,-.04f,.2f},{.07f,.05f,.04f},rgb(0xf5857a),{},14);
  float frown=max(droop,flop),smile=max(happy,s(3.05f,3.2f,t)*s(3.9f,3.7f,t));
  float curve=.035f*smile-.035f*frown+.012f;
  d.tube(CLAY,12,6,[&](float u){float q=u*2-1;return head+face*(.17f+.05f*q)+V{0,-.09f+curve*q*q*1.6f,.165f-.02f*q};},rgb(0x7a3426),.017f);
  if(reach>.3f&&t<2.3f)pressed(d,head+face*.18f+V{0,-.08f,.14f},{.045f,.055f,.04f},rgb(0x7a3426),{},12);
  // eyestalks look at the berry
  V gaze=norm(bc-head);
  if(t>2.95f&&t<3.35f)gaze=norm(V{1,.55f,.3f});
  gaze=norm(mix(gaze,V{0,-.3f,1},droop*.8f));
  for(int i=0;i<2;i++){
    float zs=i?1.f:-1.f;
    V across=norm(cross(face,Y));if(across.z<0&&face.x>0)across=-across;
    V base=head+V{0,.14f,0}+mix(Z*.09f,across*.12f,eat)*zs;
    V up=norm(V{0,1,.0f}+face*(.1f+.1f*zs)+mix(V{.16f*zs,0,.12f*zs},across*(.35f*zs),eat));
    up=norm(mix(up,V{.5f*face.x+.2f*zs,.3f,.3f*zs},droop));
    float L=.34f+.24f*tall-.06f*droop-.06f*eat+.015f*sinf(t*5+i*2);
    V end=base+up*L+face*(.07f*(1-droop));
    V mid=mix(base,end,.5f)-face*.06f;
    d.tube(CLAY,12,9,[&](float u){return bez(base,mid,end,u);},skin,.062f,.045f);
    V e=end+up*.05f;float R=.14f;
    if(happy>.5f){
      pressed(d,e,gray(R*.92f),skin,{},22);
      d.tube(CLAY,14,7,[&](float u){float q=u*2-1;return e+V{q*.09f,.04f-.07f*q*q,R*.95f};},rgb(0x3b2016),.022f);
    }else{
      d.ell(GLAZE,e,{R,R*(1-.85f*blink),R},rgb(0xfff8ea),{},24);
      V g=norm(gaze*.8f+V{0,0,1});
      d.ell(GLAZE,e+g*(R*.82f),{.066f,.066f*(1-.9f*blink),.066f},rgb(0x1d1216),{},16);
      if(blink<.4f)d.ell(BRIGHT,e+g*(R*1.3f)+V{-.025f,.03f,0},gray(.018f),rgb(0xffffff),{},8);
    }
  }
  // crumbs off the bite
  if(t>6.25f)for(int i=0;i<9;i++){float u=t-6.27f;int h=i*7+91;
    V p=bc+V{.38f,.05f,.2f}+V{(.2f+.6f*rnd(h))*u,(1.2f*rnd(h+1))*u-3.2f*u*u,.4f*rnd(h+2)*u};p.y=max(p.y,.04f);
    pressed(d,p,gray(.03f+.025f*rnd(h+3)),red,{},8);}
}
}
int main(int argc,char**argv){
  if(argc!=5)return 2;
  Stage d('a',atoi(argv[1]),atoi(argv[2]));
  for(int i=atoi(argv[3]),n=i+atoi(argv[4]);i<n;i++){
    float t=(i/2*2)/24.f;
    d.frame=i/2*2;d.verts.clear();d.faces.clear();
    float push=snail::key(t,{{5.1f,0},{6.3f,1}});
    float pan=.5f*snail::key(t,{{2.9f,0},{3.6f,1},{4.7f,1},{5.6f,0}});
    V target=mix(V{-.02f,1.85f,0},V{-.12f,1.35f,0},push)+V{pan,0,0};
    d.view(target+V{.25f,1.35f,11.f},target,mix(V{3.5f,0,0},V{3.15f,0,0},push).x,{0,1,0},30.f);
    d.sun({-.6f,1.0f,.75f},{0,1.6f,0},9.f);
    d.key={1.12f,.94f,.74f};d.edge={.9f,.62f,.36f};d.ground=rgb(0xa08a5c);d.sky=rgb(0xa8d0ee);
    d.ambient=.30f;d.fill=.13f;d.softness=.09f;
    d.fogColour=rgb(0xbfdcd2);d.fogAmount=.45f;d.fogStart=1.f;d.fogEnd=9.f;
    d.zenith=rgb(0x5fa6cc);d.horizon=rgb(0xf8e2b4);
    d.vignette=.45f;d.exposure=1.02f;d.bloom=.03f;d.keep=.7f;d.grain=2.f;
    snail::set(d,t);snail::act(d,t);
    d.raster<true>();d.raster<false>();d.resolve();d.print();
  }
}
