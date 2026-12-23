// Complete relaxed first-hit search with set quotient, bounded per depth.
// Budget exhaustion is UNKNOWN; previously excluded depths remain certified.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <unordered_set>
#include <vector>
#include <cmath>
using U=uint64_t;using A=std::array<U,16>;
struct Hash{size_t operator()(A const&a)const{U h=0xcbf29ce484222325ULL;for(U x:a)h=(h^x)*0x100000001b3ULL;return h;}};
U lim,small,visits,cap=160000;int nS;std::vector<U>T;std::unordered_set<A,Hash> seen[10];bool budget;
bool has(A const&a,int n,U x){return std::binary_search(a.begin(),a.begin()+n,x);}
bool direct(A const&a,int n,U t){
 for(int i=0;i<n;i++){U x=a[i];
 if(t>x&&has(a,n,t-x))return true;
 if(x<=lim-t&&has(a,n,x+t))return true;
 if(t%x==0&&has(a,n,t/x))return true;
 if(x<=lim/t&&has(a,n,x*t))return true;
 }
 return false;
}
bool growth(U m,int d){while(d--&&m<small){U p=m>lim/m?lim:m*m;U z=m>lim/2?lim:m*2;m=std::max(p,z);}return m>=small;}
std::vector<U> next(A const&a,int n){
 std::vector<U>v;
 auto add=[&](U x){if(x&&x<=lim&&!has(a,n,x))v.push_back(x);};
 for(int i=0;i<n;i++)for(int j=i;j<n;j++){U x=a[i],y=a[j];if(x<=lim-y)add(x+y);add(y-x);if(x<=lim/y)add(x*y);if(y%x==0)add(y/x);}
 std::sort(v.begin(),v.end());v.erase(std::unique(v.begin(),v.end()),v.end());return v;
}
bool dfs(A const&a,int n,int d){
 if(!growth(a[n-1],d))return false;
 if(!seen[d].insert(a).second)return false;
 if(++visits>cap){budget=true;return false;}
 for(U t:T)if(direct(a,n,t))return true;
 if(d<=1)return false;
 auto N=next(a,n);
 if(d==2){
 // Last helper must generate a target in one instruction, so invert every
 // possible operand including doubling and squaring.
 for(U t:T){
  auto ok=[&](U h){return h&&std::binary_search(N.begin(),N.end(),h);};
  if(t%2==0&&ok(t/2))return true;
  U q=sqrt((long double)t);while(q+1<=t/(q+1))q++;while(q>t/q)q--;if(q*q==t&&ok(q))return true;
  for(int i=0;i<n;i++){U x=a[i];if((t>x&&ok(t-x))||(x>t&&ok(x-t))||(x<=lim-t&&ok(t+x))||(t%x==0&&ok(t/x))||(x%t==0&&ok(x/t))||(x<=lim/t&&ok(x*t)))return true;}
 }
 return false;
 }
 for(auto it=N.rbegin();it!=N.rend();++it){
 A b=a;auto j=std::lower_bound(b.begin(),b.begin()+n,*it);std::move_backward(j,b.begin()+n,b.begin()+n+1);*j=*it;
 if(dfs(b,n+1,d-1))return true;if(budget)return false;
 }return false;
}
int main(){std::string id;int ns,nt;
 while(std::cin>>id>>lim>>ns>>nt){
 A a{};std::vector<U>S(ns);for(U&x:S)std::cin>>x;std::sort(S.begin(),S.end());S.erase(std::unique(S.begin(),S.end()),S.end());ns=S.size();std::copy(S.begin(),S.end(),a.begin());T.clear();
 for(int i=0;i<nt;i++){U x;std::cin>>x;if(!has(a,ns,x))T.push_back(x);}
 if(T.empty()){std::cout<<id<<" 0 0 exact 0\n";continue;}
 small=*std::min_element(T.begin(),T.end());int d=1;U total=0;bool exact=false;
 while(!growth(a[ns-1],d))d++;
 for(;d<=7;d++){
  for(auto&v:seen)v.clear();visits=0;budget=false;
  exact=dfs(a,ns,d);total+=visits;
  if(exact||budget)break;
 }
 std::cout<<id<<" "<<d<<" "<<T.size()+d-1<<" "<<(exact?"exact":budget?"budget":"exhausted")<<" "<<total<<std::endl;
 }
}
