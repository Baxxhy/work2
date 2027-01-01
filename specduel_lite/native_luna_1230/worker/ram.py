"""Isolated tmpfs testbed, adapted from specduel_v39/ram_score.py."""
import hashlib, io, tarfile, fcntl
def check(container,cmd):
    rc,data=container.exec_run(['/bin/bash','-euc',cmd])
    if rc:raise RuntimeError((rc,data[-300:]))
    return data


def mount(image,image_id,SPOOL,run_id):
    LABEL={'specduel.openhands':run_id}
    SPOOL.mkdir(exist_ok=True,parents=True)
    import docker
    import harness
    client=docker.DockerClient(base_url='unix:///run/mutate-docker.sock',timeout=600)
    assert client.info()['DockerRootDir']=='/root/lby-docker'
    assert client.images.get(image).id==image_id
    constraints=dict(cpu_shares=48,nano_cpus=2*10**9,mem_limit='4g',memswap_limit='4g')
    # The reference setup replaces /testbed/*, reinitializes .git and preserves dotfiles.
    # Preserve those dotfiles including symlinks, modes and timestamps from the same image.
    key=hashlib.sha256(image_id.encode()).hexdigest()
    bundle=SPOOL/(key+'.tar')
    hidden="find . -maxdepth 1 -name '.*' ! -name . ! -name .git -print0 | LC_ALL=C sort -z | tar --sort=name -cf - --null -T -"
    with (SPOOL/(key+'.lock')).open('a') as guard:
        fcntl.flock(guard,fcntl.LOCK_EX)
        if not bundle.exists():
            c=client.containers.run(image,command=['sleep','infinity'],network_mode='none',
                                    detach=True,read_only=True,labels=LABEL,**constraints)
            try:
                assert c.image.id==image_id
                data=check(c,"set -o pipefail; cd /testbed; test $(stat -c '%a:%u:%g' .) = 755:0:0; "+hidden)
                assert 0<len(data)<32*1024**2
                tmp=bundle.with_suffix('.new')
                tmp.write_bytes(data)
                tmp.replace(bundle)
            finally:c.remove(force=True)
    data=bundle.read_bytes()
    archive=io.BytesIO()
    with tarfile.open(fileobj=archive,mode='w') as tar:
        member=tarfile.TarInfo('v39-dotfiles.tar')
        member.size=len(data)
        tar.addfile(member,io.BytesIO(data))
    native=harness.r.native_run

    def ram(collection,tag,*args,**opts):
        assert opts['network_mode']=='none' and not opts.get('tmpfs')
        opts.update(constraints)
        opts.setdefault('labels',{}).update(LABEL)
        opts['tmpfs']={'/testbed':'size=2g,mode=0755,exec,nodev,nosuid'}
        c=native(collection,tag,*args,**opts)
        try:
            assert c.image.id==image_id
            assert c.put_archive('/tmp',archive.getvalue())
            recheck=check(c,"set -o pipefail; cd /testbed; test $(stat -fc %T .) = tmpfs; "
                            "tar xf /tmp/v39-dotfiles.tar; unlink /tmp/v39-dotfiles.tar; "+hidden)
            assert recheck==data, ('original and restored dotfiles differ',len(data),len(recheck))
            print('tmpfs',image_id,len(data))
            return c
        except BaseException:
            c.remove(force=True)
            raise
    harness.r.native_run=ram


