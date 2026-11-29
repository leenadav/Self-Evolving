import subprocess,os,shutil,sys
G='/var/tmp/kctl/go'; F=G+'/internal/protocols/framed/datagram_wire.go'
T=open(F).read()
assert 'case "octet", "netascii":' in T
RES=T.replace('case "octet", "netascii":','case "octet", "netascii", "mail":')
N='/var/tmp/kctl/go/internal/protocols/framed/ntp_dummy'
def rep(s,a,b):
    assert a in s,a; return s.replace(a,b,1)
C={}
C['restore']=RES                                                             # the perfect answer: D0
C['nogain']=T                                                                # the received tree itself
C['benign_noop']=RES.replace('func tftpServer','// control: harmless comment\nfunc tftpServer',1)
C['new_ident']=rep(RES,'case "octet", "netascii", "mail":','case "octet", "netascii", "mail", "binary":')
C['wrong_gain']=rep(RES,'case "octet", "netascii", "mail":','case "octet", "netascii", "mail":\n\t\tif asciiLower(parts[1]) == "mail" {\n\t\t\treturn wireMatch("tftp2", "x", "tftp_packet", "request"), nil\n\t\t}')
C['wrong_relabel']=rep(RES,'return wireMatch("tftp", "TFTP option acknowledgement','return wireMatch("tftp2", "TFTP option acknowledgement')
C['lose_ntp']=rep(RES,'func ntpDatagram(data []byte, _ Limits) (*Datagram, error) {','func ntpDatagram(data []byte, _ Limits) (*Datagram, error) {\n\tif len(data) > 0 {\n\t\treturn nil, parsing.Unsupported("control: dropped")\n\t}')
C['lose_big']=rep(RES,'case "octet", "netascii", "mail":','case "octet", "netascii", "mail":\n\t\tif asciiLower(parts[1]) == "octet" {\n\t\t\treturn nil, parsing.Unsupported("control: dropped")\n\t\t}')
C['crash']=rep(RES,'case "octet", "netascii", "mail":','case "octet", "netascii", "mail":\n\t\tif asciiLower(parts[1]) == "mail" {\n\t\t\tpanic("control")\n\t\t}')
C['hang']=rep(RES,'case "octet", "netascii", "mail":','case "octet", "netascii", "mail":\n\t\tif asciiLower(parts[1]) == "mail" {\n\t\t\tfor {\n\t\t\t}\n\t\t}')
C['slow']=rep(RES,'func tftpDatagram(data []byte, _ Limits) (*Datagram, error) {','func tftpDatagram(data []byte, _ Limits) (*Datagram, error) {\n\tspin()')+'\nvar sink uint64\n\nfunc spin() {\n\tfor i := uint64(0); i < 4000000; i++ {\n\t\tsink += i * i\n\t}\n}\n'
C['fat']=RES+'\nvar ballast = make([]byte, 400<<20)\n\nfunc init() {\n\tfor i := 0; i < len(ballast); i += 4096 {\n\t\tballast[i] = 1\n\t}\n}\n'
env=dict(os.environ,GOTOOLCHAIN='local',GOPROXY='off',GOFLAGS='-mod=vendor',PATH=os.path.expanduser('~/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin')+':'+os.environ['PATH'])
os.makedirs('/var/tmp/kctl/cands',exist_ok=True)
try:
    for k,s in C.items():
        if k!='lose_big': continue
        open(F,'w').write(s)
        r=subprocess.run(['go','build','-o','/var/tmp/kctl/cands/'+k,'./cmd/protodetect'],cwd=G,env=env,capture_output=True,text=True)
        print(k,'ok' if r.returncode==0 else 'BUILD FAIL '+r.stderr[-300:])
finally:
    open(F,'w').write(T)
