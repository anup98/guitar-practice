# Process every audio file in the guitar inbox:
#   - Demucs (htdemucs_6s, CPU) splits it into six parts; the guitar part becomes guitar.mp3 and the other five are
#     mixed into no_guitar.mp3. Demucs does not hear a ukulele (Riptide) as guitar: when its guitar part is close to
#     silent, the "other" part (instruments it has no name for) is used as the guitar part instead, and split.json
#     says so for the page;
#   - Chordino (chord-extractor) detects the chords over time, for the page's live chord display.
# Both run in the official python image from venvs installed once from demucs-requirements.txt and
# chords-requirements.txt (the full image, not slim: the vamp package compiles at install).
# Success: songs/<name>/ gets original.<ext>, no_guitar.mp3, guitar.mp3, split.json, levels.json and chords.json.
# Failure: the file moves to failed/ with a .log next to it, so the inbox empties and the path unit cannot loop on it.
# Runs as root (docker); the containers run as GUITAR_USER so every output file is theirs.
# Env: GUITAR_ROOT, GUITAR_USER, STEMS_STATE, DEMUCS_LOCK, CHORDS_LOCK, CHORDS_SCRIPT.

image=python:3.11
cache="$STEMS_STATE/cache"
uid=$(id -u "$GUITAR_USER")
gid=$(id -g "$GUITAR_USER")

# ensure_venv DIR LOCK INSTALL_COMMAND: (re)install DIR when the lock or the image changed. The command runs in the
# image with the venv at /venv and the lock at /lock.txt.
ensure_venv() {
  local dir=$1 lock=$2 cmd=$3 sum
  sum=$(printf '%s %s' "$image" "$(sha256sum "$lock" | cut -d' ' -f1)")
  if [[ -f $dir/.lock && $(cat "$dir/.lock") == "$sum" ]]; then
    return 0
  fi
  echo "Installing $dir (first run, or the lock or image changed)"
  rm -rf "$dir" || return 1
  install -d -o "$uid" -g "$gid" "$dir" || return 1
  docker run --rm --user "$uid:$gid" -e HOME=/tmp -v "$dir:/venv" -v "$lock:/lock.txt:ro" "$image" \
    sh -c "python -m venv /venv && $cmd" || return 1
  echo "$sum" >"$dir/.lock"
}

ensure_venvs() {
  ensure_venv "$STEMS_STATE/venv" "$DEMUCS_LOCK" \
    '/venv/bin/pip install --no-cache-dir --no-deps --extra-index-url https://download.pytorch.org/whl/cpu -r /lock.txt' \
    || return 1
  # vamp builds from source and imports numpy while building, so numpy and the build tools go in first.
  # shellcheck disable=SC2016 # the $(grep) runs inside the container, against the lock mounted there
  ensure_venv "$STEMS_STATE/venv-chords" "$CHORDS_LOCK" \
    '/venv/bin/pip install --no-cache-dir $(grep -E "^(numpy|setuptools|wheel)==" /lock.txt) && /venv/bin/pip install --no-cache-dir --no-deps --no-build-isolation -r /lock.txt' \
    || return 1
}

# mean_db FILE: the file's mean loudness in dB (negative; louder is closer to 0).
mean_db() {
  ffmpeg -nostdin -hide_banner -nostats -i "$1" -af volumedetect -f null - 2>&1 |
    sed -n 's/.*mean_volume: \(-\{0,1\}[0-9.]*\) dB.*/\1/p'
}

# pick_guitar_part SONG STEMS_DIR: "guitar", or "other" when the guitar part is more than 24 dB under the whole song
# and "other" is louder than it. Measured: Riptide (ukulele) 28 dB under; guitar songs 6 to 10 dB under.
pick_guitar_part() {
  local whole guitar other
  whole=$(mean_db "$1") && guitar=$(mean_db "$2/guitar.wav") && other=$(mean_db "$2/other.wav") || return 1
  if [[ -z $whole || -z $guitar || -z $other ]]; then
    echo "Could not measure the loudness of the song and its parts" >&2
    return 1
  fi
  echo "Loudness (dB): song $whole, guitar part $guitar, other part $other" >&2
  awk -v w="$whole" -v g="$guitar" -v o="$other" 'BEGIN { print (g < w - 24 && o > g) ? "other" : "guitar" }'
}

# write_levels ORIGINAL NO_GUITAR GUITAR: levels.json, each track's mean loudness in dB, so the page can play every
# track (and the tab) at the same level.
write_levels() {
  local o n g
  o=$(mean_db "$1") && n=$(mean_db "$2") && g=$(mean_db "$3") || return 1
  if [[ -z $o || -z $n || -z $g ]]; then
    echo "Could not measure the loudness of the tracks" >&2
    return 1
  fi
  printf '{"original": %s, "no_guitar.mp3": %s, "guitar.mp3": %s}\n' "$o" "$n" "$g"
}

# Each step ends in `|| return 1`: errexit does not apply inside a function called from `if`.
split_one() {
  local input=$1 work=$2 dest=$3 ext=$4
  ensure_venvs || return 1
  ffmpeg -nostdin -loglevel error -i "$input" -vn -ac 2 -ar 44100 "$work/track.wav" || return 1
  chown -R "$uid:$gid" "$work" || return 1
  # Half the cores, so the rest of the machine stays responsive while a song splits.
  docker run --rm --user "$uid:$gid" --cpus "$(($(nproc) / 2))" \
    -e HOME=/cache -e TORCH_HOME=/cache/torch \
    -v "$STEMS_STATE/venv:/venv:ro" -v "$cache:/cache" -v "$work:/work" "$image" \
    /venv/bin/python -m demucs -n htdemucs_6s -o /work/out /work/track.wav \
    || return 1
  local stems="$work/out/htdemucs_6s/track" part s rest=()
  part=$(pick_guitar_part "$work/track.wav" "$stems") || return 1
  for s in drums bass vocals piano guitar other; do
    [[ $s == "$part" ]] || rest+=(-i "$stems/$s.wav")
  done
  ffmpeg -nostdin -loglevel error -i "$stems/$part.wav" -c:a libmp3lame -b:a 320k "$work/guitar.mp3" || return 1
  ffmpeg -nostdin -loglevel error "${rest[@]}" -filter_complex "amix=inputs=5:normalize=0" \
    -c:a libmp3lame -b:a 320k "$work/no_guitar.mp3" || return 1
  printf '{"guitarPart": "%s"}\n' "$part" >"$work/split.json" || return 1
  write_levels "$work/track.wav" "$work/no_guitar.mp3" "$work/guitar.mp3" >"$work/levels.json" || return 1
  docker run --rm --user "$uid:$gid" --cpus "$(($(nproc) / 2))" -e HOME=/cache -e NUMBA_CACHE_DIR=/cache/numba \
    -v "$STEMS_STATE/venv-chords:/venv:ro" -v "$cache:/cache" -v "$work:/work" -v "$CHORDS_SCRIPT:/chords.py:ro" "$image" \
    /venv/bin/python /chords.py /work/track.wav /work/chords.json \
    || return 1
  install -d -o "$uid" -g "$gid" -m 2775 "$dest" || return 1
  rm -f "$dest"/original.* || return 1
  mv "$work/no_guitar.mp3" "$work/guitar.mp3" "$work/split.json" "$work/levels.json" "$work/chords.json" "$dest/" || return 1
  mv "$input" "$dest/original.$ext" || return 1
  chown "$uid:$gid" "$dest"/* || return 1
  chmod 664 "$dest"/* || return 1
}

install -d -o "$uid" -g "$gid" "$cache"
failed=0
for input in "$GUITAR_ROOT"/inbox/*; do
  [[ -f $input ]] || continue
  file=$(basename "$input")
  name=${file%.*}
  ext=${file##*.}
  ext=${ext,,}
  work=$(mktemp -d "$STEMS_STATE/work.XXXXXX")
  echo "Processing $file"
  if split_one "$input" "$work" "$GUITAR_ROOT/songs/$name" "$ext" >"$work/log" 2>&1; then
    rm -f "$GUITAR_ROOT/failed/$name".*
    echo "Done: songs/$name"
  else
    cat "$work/log"
    mv "$input" "$GUITAR_ROOT/failed/$file"
    cp "$work/log" "$GUITAR_ROOT/failed/$file.log"
    chown "$uid:$gid" "$GUITAR_ROOT/failed/$file" "$GUITAR_ROOT/failed/$file.log"
    echo "FAILED: $file (moved to failed/)"
    failed=$((failed + 1))
  fi
  rm -rf "$work"
done
[[ $failed -eq 0 ]]
