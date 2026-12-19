#!/bin/sh
# Perplexity of one fixed text through one compute path. usage: ppl.sh LABEL BATCH [llama flags...]   env passes through
# Same text, same weights: paths that compute the same model agree; a path that binds a wrong weight does not.
cd "$(dirname "$0")/.." || exit 1
label=$1; batch=$2; shift 2
python3 -c "
import sys; sys.path.insert(0, 'ladder'); import ladder
for p in (ladder.MODEL, ladder.NGRAM): ladder.page_cache(p, evict=True)" 2>/dev/null
MODEL=${MODEL:-models/Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf}
NGRAM=${NGRAM-models/Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file}
out=$(llama.cpp/build/bin/llama-perplexity -m "$MODEL" ${NGRAM:+--ple "$NGRAM"} -f ladder/ppl-text.txt -c 512 --chunks 6 \
  -b "$batch" -ub "$batch" -ctk q8_0 -ctv q8_0 "$@" 2>&1)
echo "$out" > "ladder/out/ppl-$label.log"
printf '%s\tbatch=%s\t%s\t%s\n' "$label" "$batch" "$(echo "$out" | grep -a 'Final estimate' | sed 's/.*Final estimate: //')" \
  "$(echo "$out" | grep -a 'hit rate' | head -1 | sed 's/.*: hits/hits/' | cut -c1-70)" | tee -a ladder/out/ppl.tsv
