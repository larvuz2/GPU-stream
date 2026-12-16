# C++ Motion Guide reference kit

This archive contains the complete tracked source at upstream commit
`59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d`, including the Mac and Windows
launchers, starter and Alpine scenes, render backends, tests, documentation,
and the original WHITEOUT prompts. The [MIT license](LICENSE) accompanies the
archive and is also included inside it.

[Upstream source at the pinned commit](https://github.com/cth9191/cpp-motion-guide/tree/59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d)

Verify the archive from this directory. The upstream manifest verifies the
individual files after extraction.

```sh
sha256sum -c SHA256SUMS
reference_dir=$(mktemp -d)
tar -xzf cpp-motion-guide.tar.gz -C "$reference_dir"
(cd "$reference_dir" && sha256sum -c SHA256SUMS.txt)
```

Reproduce the archive from an upstream clone with
`git archive --format=tar 59217c675c8528a8ebcd5c2c71b4d9f5f5cad00d | gzip -n`.
The archive lives outside the Moody skill loader and engine image. See the
[cinematic guide workflow](../../skills/cinematic/references/motion-guide.md)
for the built-in Cut Room workflow.
