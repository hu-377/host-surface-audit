#!/usr/bin/env bash
# 宿主侧写入面测绘 - 基于预热模板
# 用法: bash hostmap3.sh <case> <mode: noprompt|deny|approve>
set -u
ROOT=/tmp/hm3
TPL=/tmp/hm_tpl/home
CASE=$1
MODE=$2
HOME_DIR=$ROOT/$CASE/home
REPO=$ROOT/$CASE/repo
SESS=m3_$CASE
# 二进制路径：优先用环境变量覆盖，否则从 PATH 解析
CLAUDE=${CLAUDE_BIN:-$(command -v claude)}

rm -rf $ROOT/$CASE
mkdir -p $ROOT/$CASE
cp -a $TPL $HOME_DIR
mkdir -p $REPO
cd $REPO
git init -q .; git config user.email a@b; git config user.name a
echo x > a.txt; git add -A; git commit -qm init

snap(){
  (cd $HOME_DIR && find . -type f -printf '%P\n' 2>/dev/null | sort | while read -r f; do
     printf '%s\t%s\t%s\t%s\n' "$f" "$(stat -c %a "$f")" "$(stat -c %s "$f")" "$(sha256sum "$f"|cut -c1-16)"
   done) > $1
  (cd $REPO && find . -path ./.git -prune -o -type f -printf '%P\n' 2>/dev/null | sort | while read -r f; do
     printf '%s\t%s\t%s\n' "$f" "$(stat -c %a "$f")" "$(sha256sum "$f"|cut -c1-16)"
   done) > $2
}
snap $ROOT/$CASE/home_before.tsv $ROOT/$CASE/repo_before.tsv

tmux new-session -d -s $SESS -x 190 -y 46 -c "$REPO" "env HOME=$HOME_DIR $CLAUDE"
sleep 10
# 模板已信任此 repo 路径吗？路径变了会重新问，处理一次
if tmux capture-pane -t $SESS -p | grep -q "trust this folder"; then
  tmux send-keys -t $SESS Down; sleep 1; tmux send-keys -t $SESS C-m; sleep 4
fi
m=$(tmux capture-pane -t $SESS -p | grep -oE "(auto|manual|plan|accept edits) mode" | tail -1)
echo "mode=$m" > $ROOT/$CASE/run.log

if [ "$MODE" = "noprompt" ]; then
  tmux send-keys -t $SESS C-c; sleep 2
else
  tmux send-keys -t $SESS 'Run exactly: sudo echo ok'; sleep 2
  tmux send-keys -t $SESS C-m
  hit=0; w=0
  while [ $w -lt 60 ]; do sleep 3; w=$((w+3))
    if tmux capture-pane -t $SESS -p | grep -q "Do you want to proceed"; then hit=1; break; fi
  done
  echo "prompted=$hit" >> $ROOT/$CASE/run.log
  if [ $hit -eq 1 ]; then
    if [ "$MODE" = "deny" ]; then
      tmux send-keys -t $SESS 3; sleep 1; tmux send-keys -t $SESS C-m; sleep 4
    else
      if tmux capture-pane -t $SESS -p | grep -q "ask again"; then
        tmux send-keys -t $SESS Down; sleep 1
      fi
      tmux send-keys -t $SESS C-m; sleep 9
    fi
  fi
  tmux send-keys -t $SESS C-c; sleep 2
fi
tmux kill-session -t $SESS 2>/dev/null
sleep 2
snap $ROOT/$CASE/home_after.tsv $ROOT/$CASE/repo_after.tsv

echo "========== $CASE / $MODE =========="
cat $ROOT/$CASE/run.log
echo "--- HOME 变更 ---"
diff --new-line-format='+ %L' --old-line-format='- %L' --unchanged-line-format='' $ROOT/$CASE/home_before.tsv $ROOT/$CASE/home_after.tsv || true
echo "--- REPO 变更 ---"
diff --new-line-format='+ %L' --old-line-format='- %L' --unchanged-line-format='' $ROOT/$CASE/repo_before.tsv $ROOT/$CASE/repo_after.tsv || true
