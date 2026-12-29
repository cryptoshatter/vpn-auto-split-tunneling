#import <Foundation/Foundation.h>
#import <CFNetwork/CFNetwork.h>
int main(int argc,char **argv) {
 @autoreleasepool {
  if (argc < 2) return 1;
  int port = argc > 2 ? atoi(argv[2]) : 8080;
  NSString *script=[NSString stringWithContentsOfURL:[NSURL URLWithString:@(argv[1])] encoding:NSUTF8StringEncoding error:nil];
  if(!script)return 1;
  int errors=0;
  for(NSString *h in @[@"www.douyin.com",@"v26-web.douyinvod.com",@"weixin.qq.com",@"abc.huanle.qq.com",@"wxsmw.wxs.qq.com",@"pgdt.gtimg.cn",@"www.baidu.com",@"www.taobao.com",@"192.168.1.1",@"111.62.193.55",@"chatgpt.com",@"api.openai.com",@"x.com",@"www.google.com",@"github.com",@"8.8.8.8"]) {
   NSURL *url=[NSURL URLWithString:[@"https://" stringByAppendingString:h]];
   CFErrorRef err=NULL;
   NSArray *a=CFBridgingRelease(CFNetworkCopyProxiesForAutoConfigurationScript((__bridge CFStringRef)script,(__bridge CFURLRef)url,&err));
   if (err) {NSLog(@"%@",CFBridgingRelease(err));return 2;}
   NSDictionary *item=a.firstObject;
   BOOL isDirect=[item[(__bridge NSString *)kCFProxyTypeKey] isEqual:(__bridge NSString *)kCFProxyTypeNone];
   BOOL isProxy=[item[(__bridge NSString *)kCFProxyHostNameKey] isEqual:@"127.0.0.1"] && [item[(__bridge NSString *)kCFProxyPortNumberKey] intValue]==port;
   printf("%s %s\n",h.UTF8String,isDirect?"DIRECT":isProxy?"PROXY":"unknown");
   if([@[@"chatgpt.com",@"api.openai.com",@"x.com",@"www.google.com",@"github.com",@"8.8.8.8"] containsObject:h] ? !isProxy : !isDirect)errors++;
  }
  return errors;
 }
}
