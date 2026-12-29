#import <Foundation/Foundation.h>
@interface Check:NSObject<NSURLSessionTaskDelegate>
@end
@implementation Check
- (void)URLSession:(NSURLSession *)session task:(NSURLSessionTask *)task didFinishCollectingMetrics:(NSURLSessionTaskMetrics *)metrics {
 for(NSURLSessionTaskTransactionMetrics *m in metrics.transactionMetrics) {
  printf("%s %s %s HTTP %ld\n",m.request.URL.host.UTF8String,m.proxyConnection?"PROXY":"DIRECT",m.remoteAddress.UTF8String,(long)((NSHTTPURLResponse *)m.response).statusCode);
 }
}
@end
int main(void) {
 @autoreleasepool {
  Check *delegate=[Check new];
  NSURLSession *s=[NSURLSession sessionWithConfiguration:NSURLSessionConfiguration.ephemeralSessionConfiguration delegate:delegate delegateQueue:nil];
  dispatch_group_t group=dispatch_group_create();
  for(NSString *h in @[@"www.douyin.com",@"weixin.qq.com",@"x.com",@"chatgpt.com",@"www.google.com",@"v26-web.douyinvod.com"]) {
   dispatch_group_enter(group);
   NSMutableURLRequest *req=[NSMutableURLRequest requestWithURL:[NSURL URLWithString:[@"https://" stringByAppendingString:h]]];
   req.timeoutInterval=9;
   req.HTTPMethod=@"HEAD";
   [[s dataTaskWithRequest:req completionHandler:^(NSData *d,NSURLResponse *r,NSError *err){
     if(err) printf("%s error %ld\n",h.UTF8String,(long)err.code);
     dispatch_group_leave(group);
   }] resume];
  }
  dispatch_group_wait(group,dispatch_time(DISPATCH_TIME_NOW,15*NSEC_PER_SEC));
 }
 return 0;
}
