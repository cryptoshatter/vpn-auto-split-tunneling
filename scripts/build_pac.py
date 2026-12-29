import argparse, ipaddress, pathlib, re, json

parser = argparse.ArgumentParser(
    description="Compile the two local rule lists into a macOS PAC file"
)
parser.add_argument("directory", type=pathlib.Path)
parser.add_argument("--port", type=int, default=8080)
args = parser.parse_args()
if not 1 <= args.port <= 65535:
    parser.error("Invalid HTTP proxy port")
root = args.directory
domains = set()
for line in (root / "domains.conf").read_text().splitlines():
    match = re.fullmatch(r"server=/([a-zA-Z0-9.-]+)/[^/]+", line.strip())
    if match:
        domains.add(match[1].lower())
domains.update(
    "douyin.com douyincdn.com douyinpic.com douyinstatic.com douyinvod.com douyinliving.com idouyinpic.com idouyinstatic.com idouyinvod.com idouyinliving.com amemv.com iesdouyin.com weixin.qq.com wx.qq.com wxs.qq.com servicewechat.com weixinbridge.com wxgateway.com wx.gtimg.com qpic.cn qlogo.cn wxapp.tc.qq.com vweixinf.tc.qq.com weixinf.tc.qq.com weixinc2c.tc.qq.com vweixinthumb.tc.qq.com snsvideo.c2c.wechat.com huanle.qq.com pgdt.gtimg.cn".split()
)
alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz{}"


def encode(n, size):
    return "".join(
        alphabet[n >> shift & 63] for shift in reversed(range(0, size * 6, 6))
    )


def digest(name):
    a, b = 2166136261, 5381
    for c in name.encode():
        a = ((a ^ c) * 16777619) & 0xFFFFFFFF
        b = (b * 33 + c) & 0xFFFFFFFF
    return encode(a, 4) + encode(b, 4)


codes = sorted(set(map(digest, domains)))
if len(codes) != len(domains):
    raise ValueError("Duplicate domain codes")
nets = [
    ipaddress.IPv4Network(line.strip())
    for line in (root / "china.txt").read_text().splitlines()
    if line.strip()
]
nets.extend(
    map(
        ipaddress.IPv4Network,
        [
            "0.0.0.0/8",
            "10.0.0.0/8",
            "100.64.0.0/10",
            "127.0.0.0/8",
            "169.254.0.0/16",
            "172.16.0.0/12",
            "192.168.0.0/16",
            "224.0.0.0/4",
        ],
    )
)
ranges = []
for net in ipaddress.collapse_addresses(nets):
    start, end = int(net.network_address), int(net.broadcast_address)
    if ranges and start == ranges[-1][1] + 1:
        ranges[-1][1] = end
    else:
        ranges.append([start, end])
if len(domains) < 80000 or len(ranges) < 1000:
    raise ValueError("Check for incomplete downloads")
data = (
    'var alphabet="'
    + alphabet
    + '";\nvar names="'
    + "".join(codes)
    + '";\nvar ranges='
    + json.dumps(ranges, separators=(",", ":"))
    + ";\n"
)
js = r"""
function encode24(n) {
    return alphabet[(n>>>18)&63]+alphabet[(n>>>12)&63]+alphabet[(n>>>6)&63]+alphabet[n&63];
}
function domestic(name) {
    var a=2166136261,b=5381;
    for(var i=0;i<name.length;i++) {
        var c=name.charCodeAt(i);
        a=Math.imul(a^c,16777619);
        b=(b*33+c)|0;
    }
    var key=encode24(a)+encode24(b), lo=0,hi=names.length/8-1;
    while(lo<=hi) {
        var mid=(lo+hi)>>>1, value=names.substr(mid*8,8);
        if(value===key) return true;
        if(value<key) lo=mid+1;
        else hi=mid-1;
    }
    return false;
}
function domesticIP(host) {
    var parts=host.split('.'),ip=0;
    for(var i=0;i<4;i++) ip=ip*256+Number(parts[i]);
    var lo=0,hi=ranges.length-1;
    while(lo<=hi) {
        var mid=(lo+hi)>>>1;
        if(ip<ranges[mid][0]) hi=mid-1;
        else if(ip>ranges[mid][1]) lo=mid+1;
        else return true;
    }
    return false;
}
function FindProxyForURL(url,host) {
    var proxy='PROXY 127.0.0.1:8080';
    host=host.toLowerCase().replace(/\.$/,'').replace(/^\[|\]$/g,'');
    if(host.indexOf(':')>=0) return /^(::1$|::?$|f[cd][0-9a-f]{2}:|fe[89ab][0-9a-f]:)/.test(host)?'DIRECT':proxy;
    if(host.indexOf('.')<0 || /\.(local|lan|home\.arpa|localhost|cn|xn--fiqs8s|xn--fiqz9s)$/.test(host)) return 'DIRECT';
    if(/(^|\.)(openai\.com|chatgpt\.com|oaistatic\.com|oaiusercontent\.com|x\.com|t\.co|twitter\.com|twimg\.com|google\.com|googleapis\.com|gstatic\.com|youtube\.com|googlevideo\.com|github\.com|githubusercontent\.com)$/.test(host)) return proxy;
    if(/^(\d{1,3}\.){3}\d{1,3}$/.test(host)) return domesticIP(host)?'DIRECT':proxy;
    while(host.indexOf('.')>=0) {
        if(domestic(host)) return 'DIRECT';
        host=host.substring(host.indexOf('.')+1);
    }
    return proxy;
}
"""
pac = data + js.replace("127.0.0.1:8080", f"127.0.0.1:{args.port}")
print("Domains", len(codes), "ranges", len(ranges), "PAC bytes", len(pac))
if len(pac) >= 1048576:
    raise ValueError("PAC exceeds the browser size budget")
(root / "proxy.pac").write_text(pac)
