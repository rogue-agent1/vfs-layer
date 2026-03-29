#!/usr/bin/env python3
"""Virtual File System layer with mount points and inode simulation."""
import sys, time

class Inode:
    _next = 0
    def __init__(self, is_dir=False, size=0):
        Inode._next += 1; self.ino = Inode._next
        self.is_dir, self.size = is_dir, size
        self.data, self.children = b"", {}
        self.ctime = self.mtime = time.time()

class FileSystem:
    def __init__(self, name="rootfs"):
        self.name, self.root = name, Inode(is_dir=True)
    def _resolve(self, path, node=None):
        node = node or self.root
        parts = [p for p in path.split("/") if p]
        for p in parts:
            if not node.is_dir: return None
            if p not in node.children: return None
            node = node.children[p]
        return node
    def mkdir(self, path):
        parts = [p for p in path.split("/") if p]
        node = self.root
        for p in parts:
            if p not in node.children: node.children[p] = Inode(is_dir=True)
            node = node.children[p]
        return node
    def create(self, path, data=b""):
        parts = [p for p in path.split("/") if p]
        parent = self._resolve("/".join(parts[:-1])) or self.root
        inode = Inode(size=len(data)); inode.data = data
        parent.children[parts[-1]] = inode; return inode
    def read(self, path):
        node = self._resolve(path)
        return node.data if node and not node.is_dir else None
    def write(self, path, data):
        node = self._resolve(path)
        if node and not node.is_dir:
            node.data = data; node.size = len(data); node.mtime = time.time(); return True
        return False
    def ls(self, path="/"):
        node = self._resolve(path)
        if node and node.is_dir: return list(node.children.keys())
        return None
    def stat(self, path):
        node = self._resolve(path)
        if node: return {"ino": node.ino, "is_dir": node.is_dir, "size": node.size}
        return None

class VFS:
    def __init__(self): self.mounts = {"/": FileSystem()}
    def mount(self, path, fs): self.mounts[path] = fs
    def _find_fs(self, path):
        best = "/"; best_fs = self.mounts["/"]
        for mp, fs in self.mounts.items():
            if path.startswith(mp) and len(mp) > len(best):
                best, best_fs = mp, fs
        rel = path[len(best):] or "/"
        return best_fs, rel
    def ls(self, path="/"): fs, rel = self._find_fs(path); return fs.ls(rel)
    def read(self, path): fs, rel = self._find_fs(path); return fs.read(rel)

def main():
    if len(sys.argv) < 2: print("Usage: vfs_layer.py <demo|test>"); return
    if sys.argv[1] == "test":
        fs = FileSystem()
        fs.mkdir("/docs"); fs.create("/docs/readme.txt", b"Hello")
        assert fs.read("/docs/readme.txt") == b"Hello"
        assert fs.ls("/docs") == ["readme.txt"]
        assert fs.write("/docs/readme.txt", b"Updated")
        assert fs.read("/docs/readme.txt") == b"Updated"
        s = fs.stat("/docs"); assert s["is_dir"]
        s2 = fs.stat("/docs/readme.txt"); assert not s2["is_dir"]; assert s2["size"] == 7
        assert fs.stat("/nonexistent") is None
        # VFS mounts
        vfs = VFS(); ext = FileSystem("ext")
        ext.create("/data.bin", b"binary"); vfs.mount("/mnt/usb", ext)
        assert vfs.read("/mnt/usb/data.bin") == b"binary"
        print("All tests passed!")
    else:
        fs = FileSystem()
        fs.mkdir("/home"); fs.create("/home/file.txt", b"content")
        print(f"ls /: {fs.ls('/')}"); print(f"ls /home: {fs.ls('/home')}")
        print(f"read: {fs.read('/home/file.txt')}")

if __name__ == "__main__": main()
