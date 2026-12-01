#!/bin/bash
# 把小文件按体积分批（默认 ≤800KB/批）commit+push，绕过代理单次上传~1MB限制。
# 每批双重校验：HEAD 必须前进 + ls-remote 必须等于新 HEAD；push/ls-remote 各 3 次重试。
# 用法: push_small_files.sh <repo> <相对目录> [每批字节上限]
set -u
if [ $# -lt 2 ]; then
  echo "用法: push_small_files.sh <repo> <相对目录> [上限字节]"; exit 2
fi
R=$(cd "$1" && pwd) || exit 2
DIR="$2"
LIMIT="${3:-800000}"
ok=0; fail=0
batch=(); batch_size=0
push_batch() {
  [ ${#batch[@]} -eq 0 ] && return 0
  before=$(git -C "$R" rev-parse HEAD)
  git -C "$R" add -- "${batch[@]}" || return 1
  local staged
  staged=$(git -C "$R" diff --cached --name-only | wc -l)
  [ "$staged" -gt 0 ] || { echo "FAIL stage-empty batch"; return 1; }
  git -C "$R" commit -q -m "同步 $DIR 小文件批次（${#batch[@]} 个，绕代理1MB上传限制）" || return 1
  after=$(git -C "$R" rev-parse HEAD)
  [ "$before" != "$after" ] || { echo "FAIL head-not-advanced"; return 1; }
  local pushed=0
  for attempt in 1 2 3; do
    if git -C "$R" push origin main > /tmp/push_small_$ok.log 2>&1; then pushed=1; break; fi
    echo "retry push batch (attempt $attempt)"; sleep 10
  done
  [ "$pushed" -eq 1 ] || { echo "FAIL push"; cat /tmp/push_small_$ok.log; return 1; }
  local remote=""
  for attempt in 1 2 3; do
    remote=$(git -C "$R" ls-remote origin main 2>/dev/null | cut -f1)
    [ -n "$remote" ] && break
    sleep 5
  done
  [ "$remote" = "$after" ] || { echo "FAIL remote-mismatch local=$after remote=$remote"; return 1; }
  ok=$((ok+1))
  echo "OK batch $ok: ${#batch[@]} files, $(numfmt --to=iec $batch_size 2>/dev/null || echo $batch_size)B -> $after"
  batch=(); batch_size=0
}
while IFS=$'\t' read -r size rel; do
  [ -z "$rel" ] && continue
  if [ $((batch_size + size)) -gt "$LIMIT" ] && [ ${#batch[@]} -gt 0 ]; then
    push_batch || { fail=1; break; }
  fi
  batch+=("$rel"); batch_size=$((batch_size + size))
done < <(git -C "$R" ls-files --others --exclude-standard -- "$DIR" | while IFS= read -r f; do printf '%s\t%s\n' "$(stat -c%s "$R/$f")" "$f"; done)
[ "$fail" -eq 0 ] && { push_batch || fail=1; }
[ "$fail" -eq 0 ] || exit 1
echo "DONE $ok batches pushed and verified"
