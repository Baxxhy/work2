"""Same experimental worker, staging a clean offline Meson build before patching /testbed."""
import hashlib, time, sys, io, tarfile
import worker
from worker import BASE,ROOT,read
def wait(path,seconds=2000):
    start=time.monotonic()
    while not path.exists():
        if time.monotonic()-start>seconds:raise TimeoutError(path)
        time.sleep(2)

def install(arm):
    original=worker.mount
    def mount(image,image_id,spool,slot):
        if arm in ('T','S'):wait(ROOT/slot/'D'/'lock.json')
        if arm=='score':
            for a in 'DST':wait(ROOT/slot/a/'lock.json')
        original(image,image_id,spool,slot)
        folder=ROOT/'build'/image_id.split(':')[1]
        if not folder.exists():return
        wait(folder/'ready.json')
        rec=read(folder/'ready.json')
        buf=(folder/'build.tar').read_bytes()
        assert rec['image']==image_id and hashlib.sha256(buf).hexdigest()==rec['sha256']
        # Docker put_archive on the tmpfs mount itself may write to the hidden
        # image layer. Copy via /tmp, then unpack with nanosecond mtimes intact.
        payload=io.BytesIO()
        with tarfile.open(fileobj=payload,mode='w') as tf:
            info=tarfile.TarInfo('native-build.tar')
            info.size=len(buf)
            tf.addfile(info,io.BytesIO(buf))
        del buf
        import harness
        native=harness.docker_runner.exec_run_with_timeout
        def restore(container,cmd,*args,**kwargs):
            needle='cp -r /root/my_repo/* /testbed/'
            if needle not in cmd:return native(container,cmd,*args,**kwargs)
            rc,data=native(container,cmd.replace(needle,'cp -rp /root/my_repo/* /testbed/'),*args,**kwargs)
            if rc:return rc,data
            assert container.image.id==image_id
            assert container.put_archive('/tmp',payload.getvalue())
            code,out=container.exec_run(['bash','-ec','cd /testbed; tar xf /tmp/native-build.tar; unlink /tmp/native-build.tar; export PATH=/opt/miniconda3/envs/testbed/bin:$PATH; set -- build/*/build.ninja; ninja -C "$(dirname "$1")" -j 2 >/tmp/ready.log 2>&1 || { tail -5 /tmp/ready.log; exit 1; }; tail -1 /tmp/ready.log'])
            print('offline build',rec['sha256'][:16],code,out[-240:],flush=True)
            if code:raise RuntimeError('build staging failed')
            return rc,data
        harness.docker_runner.exec_run_with_timeout=restore
    worker.mount=mount

if __name__=='__main__':
    arm,slot=sys.argv[1:]
    install(arm)
    worker.main(arm,slot)
