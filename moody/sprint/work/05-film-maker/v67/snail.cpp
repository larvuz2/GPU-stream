// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at https://mozilla.org/MPL/2.0/.
//
// V67, "The snail and the strawberry": a clay snail wants a strawberry that hangs too high. It stretches, gives up,
// climbs the stem until its own weight brings the berry down to it, and swallows it whole; the stem, let go, flings
// it out of the picture, and it comes down riding a strawberry four times the size. The program writes RGB frames
// `argv[1] x argv[2]` at 30 fps, from frame `argv[3]`, `argv[4]` of them. The story, the clay, and the figures began
// in a study another agent drew for the Scout's trial.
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
/// The strawberry at `c`, `k` times its hanging size, `squash` flattening it, with a bite out of the side toward
/// `biteDir` as `bite` reaches 1.
void berry(Stage&d,V c,float bite,float swing,float k,float squash,V biteDir){
  M R=rz(swing);
  V K{k*(1+.6f*squash),k*(1-squash),k*(1+.6f*squash)};
  biteDir=norm(biteDir);
  d.globe(CLAY,k>1.5f?110:56,k>1.5f?88:44,[&](V q,float u,float v){
    float w=.40f*(1+.22f*q.y-.10f*q.y*q.y);
    V local{q.x*w,q.y*.46f,q.z*w};
    float edge=k>1.5f?.85f:.70f;
    float hit=s(edge,edge+(k>1.5f?.07f:.14f),dot(q,biteDir)+.025f*sinf(q.y*22+q.z*19))*bite;
    local=local*(1-.40f*hit);
    V col=mix(red,rgb(0xffb9a8),sat(hit*1.4f));
    return Vertex{c+R*(local*K),col*(1+.04f*noise(local*9)),local*(1.3f*k)};});
  for(int i=0;i<46;i++){
    float y=1-2*(i+.5f)/46;if(y>.78f)continue;float a=i*2.399963f,r=sqrtf(1-y*y);
    V q{r*cosf(a),y,r*sinf(a)};if(bite>.3f&&dot(q,biteDir)>(k>1.5f?.85f:.70f))continue;
    float w=.40f*(1+.22f*y-.10f*y*y);
    d.ell(GLAZE,c+R*(V{q.x*w*1.005f,y*.462f,q.z*w*1.005f}*K),V{.022f,.03f,.022f}*K,rgb(0xffdb6a),R,8);
  }
  for(int i=0;i<7;i++){
    float a=tau*i/7+.3f;V dir{cosf(a),0,sinf(a)};
    d.loft(CLAY,12,8,[&](float u){V p=c+R*((V{0,.45f,0}+dir*(.36f*u)+Y*(.07f*sinf(pi*u)-.12f*u*u))*K);
      return Vertex{p,leafc*(.9f+.2f*u),gray(.085f*k*sinf(pi*(.12f+.86f*u)))};});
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
  d.grid(CLAY,90,60,[&](float a,float b){V p{(a-.5f)*13,0,b*11-6.5f};p.y=-.05f+.045f*noise(p*1.7f)-.9f*s(3.6f,4.5f,p.z);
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
/// Everything that changes about the snail from frame to frame; `act` fills it, `snailBody` builds it.
struct Pose{
  float yaw=0,ax=0,hop=0,climb=-.3f,onStem=0,bend=0,reach=0,droop=0,eat=0,nod=0,happy=0,smile=0,blink=0,gait=0,fat=0,wide=0,chomp=0,turn=.22f,crane=0;
  V look,mouthAt;
};
/// Build the snail in pose `p`; its head's center comes back, for the berry it swallows.
V snailBody(Stage&d,float t,const Pose&p){
  Stem st=stemAt(p.bend);
  float yaw=p.yaw,w=p.onStem;
  V F{cosf(yaw),0,sinf(yaw)};
  // foot point and up direction at an offset along the body
  auto frame=[&](float o,V&q,V&N){
    V flat=V{p.ax,.02f+p.hop,0}+F*o;
    if(w<=0){q=flat;N=Y;return;}
    float e=.42f;V a=path(st,p.climb+o-e),b=path(st,p.climb+o+e),c=path(st,p.climb+o);
    V T=norm(b-a);V n{T.y,-T.x,0};
    q=mix(flat,(a+c+b)/3+n*(.07f*s(-.2f,.3f,p.climb+o))+Z*.04f,w);N=norm(mix(Y,n,w));
  };
  float tall=sat(p.reach),flop=sat(-p.reach*3.5f),droop=p.droop,eat=p.eat,plump=1+.38f*p.fat;
  float stretch=1+.06f*p.gait-.06f*tall+.1f*flop;
  V warm=mix(skin,rgb(0xf58a62),.55f*p.fat),warm2=mix(skin2,rgb(0xffab80),.55f*p.fat);
  auto body=[&](float u){V q,N;frame(mix(-.82f,.46f,u)*stretch,q,N);
    float r=(.055f+.17f*powf(sinf(pi*(.08f+.74f*u)),.8f))*(1-.12f*flop)*plump;
    return Vertex{q+N*(r*.8f),mix(warm,warm2,.2f*u),gray(r)};};
  d.loft(CLAY,56,18,body);
  for(float u:{0.f,1.f}){Vertex e=body(u);pressed(d,e.p,gray(e.uv.x*.99f),e.col,{},18);}
  V fp,fN,sp,sN;frame(.4f*stretch,fp,fN);frame((-.2f-.16f*w)*stretch,sp,sN);
  V fwd=norm(V{-fN.y,fN.x,0});fwd=norm(mix(F,fwd,w));
  // shell: a coiled clay rope on a domed core, square to its own ground, which on the corner is not the head's
  V sfwd=norm(mix(F,norm(V{-sN.y,sN.x,0}),w));
  float squash=1-.1f*flop+.03f*p.gait;
  V sc=sp+sN*((.60f+.08f*p.fat)*squash)-Z*.08f+sfwd*(.04f*tall);
  V side=norm(cross(sfwd,sN));if(side.z<0)side=-side;
  M SR{sfwd,sN,side};
  pressed(d,sc,{.52f,.52f*squash,.30f},shellA,SR,44);
  for(float face:{1.f,-1.f})d.loft(CLAY,120,12,[&](float u){
    float a=u*tau*2.6f-.6f,r=.46f*(1-u*.93f);
    V q=sc+sfwd*(r*cosf(a))+sN*(r*sinf(a)*squash)+side*(face*(.19f+.19f*u));
    return Vertex{q,mix(shellB,rgb(0xf3d6ef),u),gray(.085f*(1-.65f*u))};});
  // neck and head
  V head=fp+fN*(.62f-.08f*w+.95f*tall-.28f*droop-.3f*flop+.04f*sinf(t*3.1f)+.06f*p.fat)+fwd*(.24f-.18f*tall+.16f*flop+.16f*w)+Z*(.14f*w);
  head=head+Y*(.55f*p.crane)-fN*(.3f*p.crane);
  head=mix(head,p.mouthAt-V{.08f*p.nod,0,0},eat)+fwd*(.3f*p.chomp)-Y*(.42f*p.chomp);
  V neck0=fp+fN*.19f;
  pressed(d,neck0,gray(.215f*plump),mix(warm,warm2,.1f),{},24);
  V ctrl=mix(neck0,head,.4f)+fN*.22f+fwd*.12f*(1-eat)+Y*(.3f*eat);
  d.loft(CLAY,30,16,[&](float u){return Vertex{bez(neck0,ctrl,head,u),mix(warm,warm2,.3f*u),gray(mix(.21f,.17f,u)*plump)};});
  V face=norm(mix(mix(fwd,V{0,0,1},p.turn),V{-.45f,-.05f,.9f},eat));
  pressed(d,head,V{.25f,.23f,.23f}*(1+.12f*p.fat),warm2,{},34);
  V toCam{0,0,1};
  for(float cheek:{-1.f,1.f}){
    V side2=norm(cross(Y,face));
    if(cheek>0||p.fat>.05f)pressed(d,head+face*.08f+V{0,-.04f,0}+mix(Z*.2f,side2*.19f,p.fat)*cheek,
      V{.07f,.05f,.04f}*(1+1.3f*p.fat),rgb(0xf5857a),{},14);
  }
  // mouth, drawn back to the skin when the head is turned to us, or it floats and shades the neck
  float proud=p.turn>.3f?.35f:1.f;
  float curve=.035f*p.smile-.035f*max(droop,flop)+.012f;
  V mf=norm(face+toCam*.6f*p.fat);
  d.tube(CLAY,12,6,[&](float u){float q=u*2-1;return head+mf*(.17f+.05f*q+.08f*p.fat*proud)+V{0,-.09f+curve*q*q*1.6f,.165f*proud-.02f*q};},rgb(0x7a3426),.017f);
  if((p.reach>.3f&&t<2.3f)||p.wide>.4f)pressed(d,head+mf*(.18f+.08f*p.fat*proud)+V{0,-.09f,.15f*proud},{.05f,.065f,.045f},rgb(0x7a3426),{},12);
  // eyestalks
  V gaze=norm(p.look-head);
  gaze=norm(mix(gaze,V{0,-.3f,1},droop*.8f));
  for(int i=0;i<2;i++){
    float zs=i?1.f:-1.f;
    float apart=max(eat,sat((p.turn-.22f)*3.f));
    V across=norm(cross(face,Y));if(across.z<0&&face.x>0)across=-across;
    V base=head+V{0,.14f,0}+mix(Z*.09f,across*.13f,apart)*zs;
    V up=norm(V{0,1,.0f}+face*(.1f+.1f*zs)+mix(V{.16f*zs,0,.12f*zs},across*(.3f*zs),apart));
    up=norm(mix(up,V{.5f*face.x+.2f*zs,.3f,.3f*zs},droop));
    float L=.34f+.24f*tall-.06f*droop-.06f*eat+.1f*p.wide+.015f*sinf(t*5+i*2);
    V end=base+up*L+face*(.07f*(1-droop));
    V mid=mix(base,end,.5f)-face*.06f;
    d.tube(CLAY,12,9,[&](float u){return bez(base,mid,end,u);},skin,.062f,.045f);
    V e=end+up*.05f;float R=.14f*(1+.22f*p.wide);
    if(p.happy>.5f){
      pressed(d,e,gray(R*.92f),skin,{},22);
      d.tube(CLAY,14,7,[&](float u){float q=u*2-1;return e+V{q*.09f,.04f-.07f*q*q,R*.95f};},rgb(0x3b2016),.022f);
    }else{
      d.ell(GLAZE,e,{R,R*(1-.85f*p.blink),R},rgb(0xfff8ea),{},24);
      V g=norm(gaze*.8f+V{0,0,1});
      d.ell(GLAZE,e+g*(R*.82f),V{.066f,.066f*(1-.9f*p.blink),.066f}*(1-.25f*p.wide),rgb(0x1d1216),{},16);
      if(p.blink<.4f)d.ell(BRIGHT,e+g*(R*1.3f)+V{-.025f,.03f,0},gray(.018f),rgb(0xffffff),{},8);
    }
  }
  return head;
}
/// Turn and move everything built since vertex `from` about `about`, as one solid thing.
void throwAbout(Stage&d,size_t from,V about,float roll,V by,float k=1){
  M R=rz(roll);
  for(size_t i=from;i<d.verts.size();i++){auto&v=d.verts[i];v.p=about+R*((v.p-about)*k)+by;v.n=R*v.n;}
}
/// A burst of `n` clay crumbs from `at`, `u` seconds after it.
void crumbs(Stage&d,V at,float u,int n,int seed,V colour,float reach){
  if(u<0||u>.8f)return;
  for(int i=0;i<n;i++){int h=i*7+seed;
    V q=at+V{bipolar(h)*reach*u,(1.6f*rnd(h+1))*u-3.6f*u*u,.5f*bipolar(h+2)*u};q.y=max(q.y,.04f);
    pressed(d,q,gray((.03f+.03f*rnd(h+3))*(1-s(.6f,.8f,u))),colour,{},8);}
}
/// Seconds cut from the wait while the snail is gone: everything from the fall on runs that much early.
const float cut=.35f;
/// The story, by the second.
void act(Stage&d,float t){
  const float fling=9.45f,drop=10.55f,land=11.05f,T=t+cut;
  Pose p;
  p.climb=key(t,{{4.45f,-.3f},{4.95f,.7f},{5.55f,1.55f},{6.75f,2.35f}});
  float bend=key(t,{{4.95f,0},{5.45f,.16f},{6.0f,.45f},{6.65f,1.07f},{6.85f,.95f},{7.05f,1.f},{8.75f,1.f},{9.45f,1.13f}});
  bend+=.02f*sinf(t*70)*s(8.85f,9.2f,t);
  float stemBend=t<fling?bend:1.13f*expf(-(t-fling)*2.6f)*cosf((t-fling)*15);
  Stem st=stemAt(stemBend);
  d.tube(CLAY,48,10,[&](float u){return st.at(u);},stemc,.085f,.055f);
  V tip=st.at(1);
  float swing=.07f*sinf(t*2.6f)+key(t,{{6.6f,0},{6.8f,.22f},{7.0f,-.12f},{7.25f,0}});
  V bc=tip+V{-.04f,-.55f,.12f};bc.y=max(bc.y,.42f);

  p.crane=pulse(4.3f,4.55f,4.8f,5.15f,t);
  p.hop=.2f*pulse(3.65f,3.8f,3.85f,4.0f,t);
  p.ax=key(t,{{0,-1.0f},{1.0f,-.7f},{2.9f,-.7f},{3.65f,.95f},{3.9f,1.15f}});
  p.yaw=pi*s(3.72f,4.38f,t);
  p.onStem=s(4.32f,4.6f,t);
  p.bend=t<fling?bend:1.13f;
  p.gait=(t<1.0f||(t>2.9f&&t<3.7f)||(t>4.45f&&t<6.7f))?sinf(t*13):0;
  p.reach=key(t,{{1.15f,0},{1.55f,.8f},{1.75f,.72f},{2.05f,1.f},{2.25f,.95f},{2.45f,-.28f},{2.65f,0}});
  p.droop=key(t,{{2.35f,0},{2.6f,1},{2.85f,.8f},{3.1f,0}});
  p.eat=key(t,{{6.5f,0},{7.25f,1},{8.45f,1},{8.8f,0}});
  p.mouthAt=bc+V{.56f,.02f,.30f};
  p.nod=key(t,{{7.3f,0},{7.45f,1},{7.6f,0},{7.75f,.8f},{7.9f,0}});
  p.fat=key(t,{{8.22f,0},{8.4f,1.18f},{8.55f,.92f},{8.7f,1}});
  p.smile=max(s(3.1f,3.25f,t)*s(4.3f,4.1f,t),s(7.5f,7.65f,t));
  p.happy=(t>7.55f&&t<8.05f)||(t>8.45f&&t<8.95f)?1:0;
  p.wide=key(t,{{9.0f,0},{9.15f,1}});
  p.blink=max({pulse(.55f,.6f,.66f,.72f,t),pulse(2.6f,2.7f,2.95f,3.05f,t)*.7f,pulse(3.12f,3.16f,3.2f,3.25f,t)});
  p.look=bc;
  if(t>3.05f&&t<3.5f)p.look={1.6f,1.8f,1.2f};
  if(t>8.9f)p.look={0,2.f,9.f};

  V mouth{};
  // out of the picture, it is not built: its shadow would still cross the far hill
  if(t<fling+.55f){
    size_t from=d.verts.size();
    mouth=snailBody(d,t,p);
    if(t>fling){
      float u=t-fling;
      V c=path(stemAt(1.13f),p.climb);
      throwAbout(d,from,c,4.6f*u,{-1.1f*u,11.f*u,0});
    }
  }
  // the hanging berry, until it is swallowed
  float gulp=s(7.98f,8.28f,t);
  if(t<8.28f){
    V at=mix(bc,mouth+V{-.16f,-.05f,.12f},gulp);
    if(gulp<.02f)d.tube(CLAY,10,8,[&](float u){return bez(tip,tip+V{-.14f,.02f,.06f},bc+V{0,.45f,0},u);},stemc,.045f,.035f);
    berry(d,at,t>7.42f?1:0,swing,1-.92f*gulp,0,{.95f,.15f,.35f});
  }else d.tube(CLAY,10,8,[&](float u){return tip+V{-.2f*u,-.18f*u*u+.04f*u,.06f*u};},stemc,.045f,.028f);
  crumbs(d,bc+V{.38f,.05f,.2f},t-7.42f,9,91,red,.8f);

  // the big one comes down, with the snail on top
  if(T>=drop){
    float fall=1-sq(sat((T-drop)/(land-drop))),u=T-land;
    float squash=u>0?.2f*expf(-u*6)*cosf(u*19):-.07f;
    const float k=2.55f;
    V c{-.2f,.44f*k*(1-squash)+6.6f*fall,.55f};
    float tilt=u>0?.09f*expf(-u*3.5f)*sinf(u*13):.12f*fall;
    float bite=s(13.2f,13.28f,T);
    berry(d,c,bite,tilt,k,squash,{-.75f,.55f,.55f});
    Pose q;
    q.ax=.2f;q.yaw=pi;q.turn=.65f;q.fat=1.f-.25f*s(11.6f,12.4f,T);
    q.hop=u>0?.55f*sinf(pi*sat(u/.34f))+.14f*sinf(pi*sat((u-.34f)/.24f)):.2f*fall;
    q.gait=T>14.f?.5f*sinf(T*9):0;
    q.wide=key(T,{{11.0f,.8f},{11.55f,0},{12.0f,0},{12.15f,1},{12.55f,1},{12.7f,0}});
    q.happy=(T>12.75f&&T<13.0f)||T>13.55f?1:0;
    q.smile=s(12.6f,12.75f,T);
    q.blink=max(pulse(11.55f,11.62f,11.68f,11.76f,T),pulse(11.85f,11.9f,11.95f,12.02f,T));
    q.look=T<12.0f?V{0,2.f,9.f}:(T<12.7f?c:V{0,2.f,9.f});
    q.chomp=key(T,{{12.95f,0},{13.2f,1},{13.35f,.8f},{13.6f,0}});
    q.nod=key(T,{{13.7f,0},{13.85f,1},{14.0f,0},{14.15f,.8f},{14.3f,0},{14.8f,0},{14.95f,.8f},{15.1f,0}});
    size_t snailFrom=d.verts.size();
    snailBody(d,t,q);
    V seat{-.02f,.46f*k*(1-squash)-.1f,.12f};
    throwAbout(d,snailFrom,{q.ax,0,0},tilt,V{c.x-q.ax,c.y,c.z}+seat,1.22f);
    crumbs(d,{c.x-.9f,.1f,c.z+.6f},u,14,17,rgb(0xc7a47c),2.4f);
    crumbs(d,{c.x+.9f,.1f,c.z+.6f},u,14,171,rgb(0xc7a47c),2.4f);
    crumbs(d,c+V{-.9f,.75f,.6f},T-13.2f,16,311,red,1.2f);
  }
}
}
int main(int argc,char**argv){
  if(argc!=5)return 2;
  Stage d('a',atoi(argv[1]),atoi(argv[2]));
  for(int i=atoi(argv[3]),n=i+atoi(argv[4]);i<n;i++){
    float t=i/30.f;
    d.frame=i;d.verts.clear();d.faces.clear();
    using snail::key;
    float pan=.42f*key(t,{{3.0f,0},{3.8f,1},{5.6f,1},{6.7f,0}});
    V target{-.02f,1.85f,0};float width=3.5f;
    target=mix(target,V{-.12f,1.4f,0},s(5.9f,7.3f,t));width=mix(width,3.15f,s(5.9f,7.3f,t));
    target=mix(target,V{-.05f,2.0f,0},s(8.6f,9.4f,t));width=mix(width,3.7f,s(8.6f,9.4f,t));
    float T=t+snail::cut;
    target=mix(target,V{-.12f,1.5f,0},s(10.0f,10.6f,T));width=mix(width,4.1f,s(10.0f,10.6f,T));
    target=mix(target,V{-.2f,1.35f,0},s(12.6f,14.0f,T));width=mix(width,3.95f,s(12.6f,14.0f,T));
    target.x+=pan;
    float u=T-11.05f;if(u>0)target.y+=.11f*expf(-u*9)*sinf(u*48);
    d.view(target+V{.25f,1.35f,11.f},target,width,{0,1,0},30.f);
    d.sun({-.6f,1.0f,.75f},{0,1.6f,0},9.f);
    d.key={1.12f,.94f,.74f};d.edge={.9f,.62f,.36f};d.ground=rgb(0xa08a5c);d.sky=rgb(0xa8d0ee);
    d.ambient=.30f;d.fill=.13f;d.softness=.09f;
    d.fogColour=rgb(0xbfdcd2);d.fogAmount=.45f;d.fogStart=1.f;d.fogEnd=9.f;
    d.zenith=rgb(0x5fa6cc);d.horizon=rgb(0xf8e2b4);
    d.vignette=.45f;d.exposure=1.02f;d.bloom=.03f;d.keep=.7f;d.grain=1.2f;
    snail::set(d,t);snail::act(d,t);
    d.raster<true>();d.raster<false>();d.resolve();d.print();
  }
}
