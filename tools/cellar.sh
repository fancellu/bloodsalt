#!/bin/sh
# The cellar with the engine as it is here. In examples/cellar itself, `blood` takes the one from GitHub, at the commit in package.lock.
# What comes after the name goes to blood:
#     sh tools/cellar.sh test cellar
#     sh tools/cellar.sh run cellar.main
# A workspace has to hold everything that its members find by path, so this puts copies of both into one, in build/cellar.
cd "$(dirname "$0")/.." || exit 1
work=build/cellar
# Not all of it: in build/cellar/build is the database.
rm -rf "$work/salt" "$work/examples" "$work/docs"
mkdir -p "$work/examples" "$work/docs/style" || exit 1
cp -R salt "$work/salt" && cp -R examples/cellar "$work/examples/cellar" && cp -R docs/style/fonts "$work/docs/style/fonts" || exit 1
mv "$work/examples/cellar/workspace.blood" "$work/examples/cellar/package.lock" "$work" || exit 1
sed -i.old 's/members: \["\."\]/members: ["salt", "examples\/cellar"]/' "$work/workspace.blood"
sed -i.old 's/{ name: "salt", source: \.Git {[^}]*} }/{ name: "salt" }/' "$work/examples/cellar/package.blood"
if ! grep -q '{ name: "salt" }' "$work/examples/cellar/package.blood" || ! grep -q '"salt", "examples' "$work/workspace.blood"; then
  echo "tools/cellar.sh: the manifests of the cellar look different now, so this would test the wrong engine" >&2
  exit 1
fi
cd "$work" || exit 1
blood pkg lock --offline > lock.log 2>&1 || blood pkg lock || exit 1
exec blood "$@"
