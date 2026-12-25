// Read stored, nested monthly ZIP from stdin. Verify every local CRC and emit only private ID/day keys + audit metadata.
// The outer archive CRC is checked by unzip; the Python orchestrator validates central members against emitted local headers.
#include <bits/stdc++.h>
#include <zlib.h>
using namespace std;
uint16_t u16(const unsigned char*p){return uint16_t(p[0])|(uint16_t(p[1])<<8);}
uint32_t u32(const unsigned char*p){return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);}
void readn(char*p,size_t n){cin.read(p,n);if(size_t(cin.gcount())!=n)throw runtime_error("short ZIP read");}
int leap(int y){return y%4==0&&(y%100!=0||y%400==0);}
int ndays(int y,int m){int a[]={31,28,31,30,31,30,31,31,30,31,30,31};return a[m-1]+(m==2&&leap(y));}
int digits(string_view s,int pos,int n){int x=0;for(int i=pos;i<pos+n;i++){if(i>=int(s.size())||s[i]<'0'||s[i]>'9')return -1;x=x*10+s[i]-'0';}return x;}
string_view trim(string_view s){while(!s.empty()&&isspace((unsigned char)s.front()))s.remove_prefix(1);while(!s.empty()&&isspace((unsigned char)s.back()))s.remove_suffix(1);return s;}
int daycode(string_view s,int y){
 s=trim(s);if(s.size()<19||s[4]!='-'||s[7]!='-'||(s[10]!=' '&&s[10]!='T')||s[13]!=':'||s[16]!=':')return -1;
 int yy=digits(s,0,4),m=digits(s,5,2),d=digits(s,8,2),h=digits(s,11,2),mi=digits(s,14,2),se=digits(s,17,2);
 if(yy!=y||m<1||m>12||d<1||d>ndays(y,m)||h<0||h>23||mi<0||mi>59||se<0||se>59)return -1;
 if(s.size()>19){if(s[19]!='.'||s.size()==20)return -1;for(size_t i=20;i<s.size();i++)if(s[i]<'0'||s[i]>'9')return -1;}
 int day=d-1;for(int j=1;j<m;j++)day+=ndays(y,j);return day;
}
int month(int y,int day){int m=1;while(day>=ndays(y,m)){day-=ndays(y,m);m++;}return m;}
string dstr(int y,int day){int m=1;while(day>=ndays(y,m)){day-=ndays(y,m);m++;}char b[16];snprintf(b,16,"%04d-%02d-%02d",y,m,day+1);return b;}
bool splitcsv(string_view s,vector<string_view>& v){
 v.clear();if(!s.empty()&&s.back()=='\r')s.remove_suffix(1);
 size_t start=0;
 while(true){
  if(start<s.size()&&s[start]=='"'){
   size_t j=start+1;
   for(;;){j=s.find('"',j);if(j==string_view::npos)return false;if(j+1<s.size()&&s[j+1]=='"'){j+=2;continue;}break;}
   v.push_back(s.substr(start+1,j-start-1)); if(j+1==s.size())break;if(s[j+1]!=',')throw runtime_error("malformed quoted field");start=j+2;
  }else{size_t j=s.find(',',start);if(j==string_view::npos){v.push_back(s.substr(start));break;}v.push_back(s.substr(start,j-start));start=j+1;}
  if(start==s.size()){v.push_back({});break;}
 }
 return true;
}
int main(int argc,char**argv){
 try{
 if(argc!=4)throw runtime_error("usage: nyc_stream YEAR MONTH PRIVATE_KEYS");
 int year=atoi(argv[1]),mo=atoi(argv[2]);ofstream key(argv[3],ios::binary);if(!key)throw runtime_error("key output failure");
 ios::sync_with_stdio(false);cin.tie(nullptr);vector<char> buf(4*1024*1024);vector<string_view> fields;fields.reserve(32);
 unsigned char h[30];int csvs=0;map<string,pair<uint32_t,uint32_t>> local,central;
 while(true){
  readn((char*)h,4);uint32_t sig=u32(h);
  if(sig==0x02014b50){
   // central directory: validate name, CRC, size against all local entries.
   do{
    unsigned char ch[46];memcpy(ch,h,4);readn((char*)ch+4,42);uint16_t fn=u16(ch+28),ex=u16(ch+30),co=u16(ch+32);string name(fn,' '),skip(ex+co,' ');readn(name.data(),fn);readn(skip.data(),skip.size());central[name]={u32(ch+16),u32(ch+24)};readn((char*)h,4);sig=u32(h);
   }while(sig==0x02014b50);
   if(sig!=0x06054b50)throw runtime_error("unsupported end central signature");unsigned char e[18];readn((char*)e,18);int n=u16(e+6),comment=u16(e+16);string sk(comment,' ');readn(sk.data(),comment);if(n!=int(central.size())||local!=central)throw runtime_error("central/local ZIP mismatch");if(cin.peek()!=EOF)throw runtime_error("unexpected bytes after ZIP end");break;
  }
  if(sig!=0x04034b50)throw runtime_error("unexpected ZIP local signature");
  readn((char*)h+4,26);uint16_t flag=u16(h+6),method=u16(h+8),fn=u16(h+26),ex=u16(h+28);uint32_t expected_crc=u32(h+14),cs=u32(h+18),us=u32(h+22);
  if((flag&8)||method!=0||cs!=us||cs==0xffffffffu)throw runtime_error("inner member not supported as stored ZIP");
  string name(fn,' '),extra(ex,' ');readn(name.data(),fn);readn(extra.data(),ex);local[name]={expected_crc,us};
  bool csv=name.size()>4&&name.substr(name.size()-4)==".csv"&&name.find("__MACOSX")==string::npos&&name.find("JC-")==string::npos&&name.find("Jersey")==string::npos;
  if(csv)csvs++;
  uint32_t crc=crc32(0,nullptr,0);size_t remain=cs;string pending="",header;int idxid=-1,idxdate=-1,idxclass=-1,nfield=-1;uint64_t raw=0,invalidid=0,invalidcls=0,invaliddate=0,kept=0,off=0;int mn=999,mx=-1;
  auto line=[&](string_view row)->bool{
    if(!splitcsv(row,fields))return false;
    if(nfield<0){
     nfield=fields.size();for(int i=0;i<nfield;i++){string s(trim(fields[i]));if(s.size()>2&&s.substr(0,3)=="\xef\xbb\xbf")s.erase(0,3);for(char&c:s)c=tolower((unsigned char)c);if(s=="ride_id")idxid=i;if(s=="started_at")idxdate=i;if(s=="member_casual")idxclass=i;if(i)header+="|";header+=s;}
     if(min({idxid,idxdate,idxclass})<0)throw runtime_error("unrecognized source header");return true;
    }
    if(row.empty())return true;
    if(int(fields.size())!=nfield)throw runtime_error("unexpected CSV field count: "+name);
    raw++;auto s=trim(fields[idxid]);uint64_t id=0;bool valid=s.size()==16;
    for(char c:s){int z=c>='0'&&c<='9'?c-'0':c>='a'&&c<='f'?c-'a'+10:c>='A'&&c<='F'?c-'A'+10:-1;if(z<0){valid=false;break;}id=(id<<4)|z;}
    if(!valid){invalidid++;return true;}
    auto c=trim(fields[idxclass]);string cl(c);for(char&ch:cl)ch=tolower((unsigned char)ch);
    if(cl!="member"&&cl!="casual"){invalidcls++;return true;}
    int d=daycode(fields[idxdate],year);if(d<0){invaliddate++;return true;}
    uint16_t code=2*d+(cl=="member");key.write((char*)&id,8);key.write((char*)&code,2);kept++;mn=min(mn,d);mx=max(mx,d);off+=month(year,d)!=mo;return true;
  };
  while(remain){
   size_t n=min(remain,buf.size());readn(buf.data(),n);crc=crc32(crc,(Bytef*)buf.data(),n);remain-=n;
   if(!csv)continue;
   const char *p=buf.data(),*end=p+n;
   while(p<end){const char* next=(const char*)memchr(p,'\n',end-p);
    if(!next){pending.append(p,end-p);break;}
    if(pending.empty()){if(!line(string_view(p,next-p))){pending.append(p,next-p);pending+='\n';}}
    else{pending.append(p,next-p);if(line(pending))pending.clear();else pending+='\n';}
    p=next+1;
   }
  }
  if(csv&&!pending.empty()&&!line(pending))throw runtime_error("unterminated CSV record");
  if(crc!=expected_crc)throw runtime_error("inner CRC mismatch");
  if(csv){if(nfield<0||!key)throw runtime_error("empty CSV or key write error");cout<<name<<"\t"<<raw<<"\t"<<kept<<"\t"<<invalidid<<"\t"<<invalidcls<<"\t"<<invaliddate<<"\t"<<(kept?dstr(year,mn):"")<<"\t"<<(kept?dstr(year,mx):"")<<"\t"<<off<<"\t"<<hex<<setw(8)<<setfill('0')<<crc<<dec<<"\t"<<us<<"\t"<<header<<"\n"; cout.flush();}
  else{cout<<"IGNORE\t"<<name<<"\n";cout.flush();}
 }
 if(!csvs||!key)throw runtime_error("no CSV / write failure");return 0;
 }catch(const exception&e){cerr<<e.what()<<"\n";return 1;}
}
