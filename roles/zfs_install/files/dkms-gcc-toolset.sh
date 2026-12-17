# Managed by Ansible: DKMS sources this before every build, so each module builds with the GCC toolset its kernel was built with
_gcc=$(sed -n 's/^CONFIG_GCC_VERSION=\([0-9]*\)/\1/p' "/lib/modules/$kernelver/build/.config" 2>/dev/null)
_gcc=$(( ${_gcc:-0} / 10000 ))
if [ -f "/opt/rh/gcc-toolset-$_gcc/enable" ]; then
    . "/opt/rh/gcc-toolset-$_gcc/enable"
fi
