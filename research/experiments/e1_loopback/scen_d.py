import os, subprocess, shutil
from harness import Scenario, VENV
S = []
def rb_setup(ports):
    t = ports["T"]; os.chmod(t, 0o755)
    for d in ("mn", "log"): os.makedirs(f"{t}/{d}", exist_ok=True); os.chmod(f"{t}/{d}", 0o777)
    os.chmod(t, 0o777)
    open(f"{t}/plugins", "w").write("[].\n")
RBENV = lambda p: {}
def rb_server(ports):
    t = ports["T"]
    env = dict(os.environ, HOME=t, RABBITMQ_NODE_IP_ADDRESS="127.0.0.1", RABBITMQ_NODE_PORT=str(ports["S"]), RABBITMQ_NODENAME="e1rb@localhost", RABBITMQ_MNESIA_BASE=f"{t}/mn", RABBITMQ_LOG_BASE=f"{t}/log",
               RABBITMQ_ENABLED_PLUGINS_FILE=f"{t}/plugins", RABBITMQ_DIST_PORT=str(ports["S3"]), ERL_EPMD_ADDRESS="127.0.0.1", RABBITMQ_PID_FILE=f"{t}/rb.pid", RABBITMQ_SERVER_START_ARGS="", LANG="C.UTF-8")
    return subprocess.Popen(["/usr/sbin/rabbitmq-server"], cwd=t, env=env, stdout=open(t + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def pk(body):
    def f(ports):
        subprocess.run([VENV, "-c", f"import pika\nc=pika.BlockingConnection(pika.ConnectionParameters('127.0.0.1',{ports['P']},socket_timeout=10))\nch=c.channel()\n{body}\nc.close()"], timeout=30, capture_output=True)
    return f
S.append(Scenario("AMQP 0-9-1", "pika 1.5 (P)", "pika 1.5.0", "1.5.0", "BSD-3-Clause", rb_server,
    [("connect", pk("pass")), ("declare_queue", pk("ch.queue_declare('q1')")), ("publish", pk("ch.queue_declare('q2');ch.basic_publish('','q2',b'hello')")), ("get", pk("ch.queue_declare('q3');ch.basic_publish('','q3',b'x');ch.basic_get('q3')")),
     ("exchange_bind", pk("ch.exchange_declare('ex1','topic');ch.queue_declare('q4');ch.queue_bind('q4','ex1','a.#')")), ("confirm", pk("ch.confirm_delivery();ch.queue_declare('q5');ch.basic_publish('','q5',b'm')")),
     ("qos_ack", pk("ch.basic_qos(prefetch_count=2);ch.queue_declare('q6');ch.basic_publish('','q6',b'z');m=ch.basic_get('q6');ch.basic_ack(m[0].delivery_tag) if m[0] else None"))],
    setup=rb_setup, srv_impl="RabbitMQ 3.12", ready_timeout=90, settle=0.8))

def tgt_setup(ports):
    os.chmod(ports["T"], 0o755)
def tgt_server(ports):
    t = ports["T"]
    env = dict(os.environ, TGT_IPC_SOCKET=f"{t}/tgtd.sock")
    p = subprocess.Popen(["tgtd", "-f", "--iscsi", f"portal=127.0.0.1:{ports['S']}"], cwd=t, env=env, stdout=open(t + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    import time; time.sleep(1.5)
    adm = lambda *a: subprocess.run(["tgtadm", "--lld", "iscsi"] + list(a), env=env, capture_output=True)
    open(f"{t}/disk.img", "wb").write(b"\0" * 4 * 1024 * 1024)
    adm("--op", "new", "--mode", "target", "--tid", "1", "-T", "iqn.2024-01.test:t1")
    adm("--op", "new", "--mode", "logicalunit", "--tid", "1", "--lun", "1", "-b", f"{t}/disk.img")
    adm("--op", "bind", "--mode", "target", "--tid", "1", "-I", "ALL")
    return p
IQN = "iqn.2024-01.test:t1"
S.append(Scenario("iSCSI", "libiscsi 1.19 utils", "libiscsi (iscsi-ls)", "1.19", "LGPL-2.1", tgt_server,
    [("ls", ["iscsi-ls", "iscsi://127.0.0.1:{P}"]), ("inq", ["iscsi-inq", "iscsi://127.0.0.1:{P}/" + IQN + "/1"]), ("readcap", ["iscsi-readcapacity16", "iscsi://127.0.0.1:{P}/" + IQN + "/1"]),
     ("ls_chap_wrong", ["iscsi-ls", "iscsi://u%p@127.0.0.1:{P}"]), ("inq_evpd", ["iscsi-inq", "-e", "1", "-c", "0", "iscsi://127.0.0.1:{P}/" + IQN + "/1"]), ("ls_lun0", ["iscsi-ls", "-s", "iscsi://127.0.0.1:{P}"]), ("swp", ["iscsi-swp", "iscsi://127.0.0.1:{P}/" + IQN + "/1"])],
    setup=tgt_setup, srv_impl="tgt (tgtd)", settle=1.0))

def nb_setup(ports):
    t = ports["T"]; os.chmod(t, 0o755)
    open(f"{t}/smb.conf", "w").write(f"[global]\nworkgroup = LAB\nnetbios name = E1HOST\ninterfaces = 127.0.0.2/8\nbind interfaces only = yes\nlock directory = {t}\npid directory = {t}\nstate directory = {t}\ncache directory = {t}\nprivate dir = {t}\nlog file = {t}/log.nmbd\nsmb ports = 4450\n")
S.append(Scenario("NetBIOS name (NBNS)", "nmblookup", "nmblookup (samba 4.19)", "4.19.5", "GPL-3", ["nmbd", "-F", "-S", "-s", "{T}/smb.conf", "--no-process-group"],
    [("lookup", ["nmblookup", "-s", "{T}/smb.conf", "-U", "127.0.0.1", "-R", "E1HOST"]), ("lookup_wg", ["nmblookup", "-s", "{T}/smb.conf", "-U", "127.0.0.1", "-R", "LAB"]), ("star", ["nmblookup", "-s", "{T}/smb.conf", "-U", "127.0.0.1", "-R", "-S", "*"]), ("missing", ["nmblookup", "-s", "{T}/smb.conf", "-U", "127.0.0.1", "-R", "NOPE"]), ("status", ["nmblookup", "-s", "{T}/smb.conf", "-U", "127.0.0.1", "-R", "-A", "127.0.0.1"])],
    setup=nb_setup, udp=True, srv_impl="nmbd", fixed=(137, 137), target_host="127.0.0.2"))
