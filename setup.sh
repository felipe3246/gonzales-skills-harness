#!/usr/bin/env bash
# Setup script for gonzales-skills-harness.
#
# Installs, into the user-scope config of Claude Code, Codex, Kiro and
# Antigravity, in this order: the skills in skills/, the guidelines in
# guidelines/AGENTS.md, the subagents in agents/ (scripts/install_agents.py)
# and the hooks in hooks/ (hooks/install_hooks.py). Each client has its own
# optional catalog packages.
#
# Usage:
#   ./setup.sh                          interactive menu
#   ./setup.sh --all                    all four tools, offer plugins in a TTY
#   ./setup.sh --claude --codex         pick tools via flags
#   ./setup.sh --antigravity --no-plugins  Antigravity skills, guidelines, subagents and hooks
#   ./setup.sh --all --with-plugins     also install plugins, no prompt
#   ./setup.sh --all --no-plugins       skip the plugins prompt entirely
#   ./setup.sh --codex --with-ub-tools  install crapper, dryer and mutator once per profile
#   Optional ub-mode tools need Git, Python 3.11+ with venv and network access.
#   ./setup.sh --all --dry-run          print what would happen, change nothing
#   ./setup.sh --all --no-agents        skip the subagents
#   ./setup.sh --all --no-hooks         skip the hooks
#   Subagents and hooks need Python 3.9+ (python3); skills and guidelines do not.
#   A real run locks the profile with python3, perl or util-linux flock.
#
#
# Re-running is safe. Every copy this script makes carries a marker file
# (.installed-from) so it can tell its own installs apart from anything else:
# its own copies are refreshed when the source changed and left alone when it
# didn't; symlinks left behind by older versions of this script are replaced
# by copies; anything else at the destination is moved to a .bak- path.
# Subagents and hooks are merged by their own installers, which keep
# third-party entries and refuse ambiguous destinations instead.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_DIR="$REPO_ROOT/skills"

# Written inside every installed copy. Its presence is how the script knows a
# directory is its own (safe to refresh); its content is the source path.
MARKER=".installed-from"

# Always-on guidelines (Karpathy principles + ub-mode coding contract +
# additions). Installed as a block delimited by these two markers inside each
# harness's global instruction file, so it can coexist with blocks written by
# other tools (the context7 plugin writes one into ~/.codex/AGENTS.md, for
# example) and be replaced in place on re-run.
GUIDELINES_SRC="$REPO_ROOT/guidelines/AGENTS.md"
G_START='<!-- project-guidelines:start -->'
G_END='<!-- project-guidelines:end -->'

# Working-tree noise that must not end up inside an install.
COPY_EXCLUDES=(".DS_Store" "__pycache__")

DO_CLAUDE=false
DO_CODEX=false
DO_KIRO=false
DO_ANTIGRAVITY=false
PLUGINS_MODE="ask"   # ask | yes | no
DRY_RUN=false
DO_AGENTS=true
DO_HOOKS=true
DO_UB_TOOLS=false
PYTHON_MIN_MAJOR=3
PYTHON_MIN_MINOR=9
ANY_FLAG=false

usage() { sed -n '/^# Usage:/,/^#$/p' "$0" | sed 's/^# //; s/^#//'; }

select_all() {
  DO_CLAUDE=true
  DO_CODEX=true
  DO_KIRO=true
  DO_ANTIGRAVITY=true
}

for arg in "$@"; do
  case "$arg" in
    --all) select_all; ANY_FLAG=true ;;
    --claude) DO_CLAUDE=true; ANY_FLAG=true ;;
    --codex) DO_CODEX=true; ANY_FLAG=true ;;
    --kiro) DO_KIRO=true; ANY_FLAG=true ;;
    --antigravity) DO_ANTIGRAVITY=true; ANY_FLAG=true ;;
    --with-plugins) PLUGINS_MODE="yes" ;;
    --no-plugins) PLUGINS_MODE="no" ;;
    --with-ub-tools) DO_UB_TOOLS=true ;;
    --dry-run) DRY_RUN=true ;;
    --no-agents) DO_AGENTS=false ;;
    --no-hooks) DO_HOOKS=false ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Argumento desconhecido: $arg" >&2; usage; exit 1 ;;
  esac
done

run() {
  if $DRY_RUN; then
    printf '  [dry-run] %s\n' "$*"
  else
    "$@" 9<&-
  fi
}

# --- interactive menu when no client was selected ---
if ! $ANY_FLAG; then
  echo "gonzales-skills-harness — setup"
  echo
  echo "Quais ferramentas configurar?"
  echo "  1) Claude Code"
  echo "  2) Codex"
  echo "  3) Kiro"
  echo "  4) Todas"
  echo "  5) Antigravity"
  read -rp "Escolha (ex: '1 3', ou '4' para todas): " -a CHOICES || CHOICES=()
  for c in "${CHOICES[@]:-}"; do
    case "$c" in
      1) DO_CLAUDE=true ;;
      2) DO_CODEX=true ;;
      3) DO_KIRO=true ;;
      4) select_all ;;
      5) DO_ANTIGRAVITY=true ;;
    esac
  done
fi

if ! $DO_CLAUDE && ! $DO_CODEX && ! $DO_KIRO && ! $DO_ANTIGRAVITY; then
  echo "Nada selecionado, saindo." >&2
  exit 1
fi

echo
printf 'Selecionado:'
$DO_CLAUDE && printf ' Claude Code'
$DO_CODEX && printf ' Codex'
$DO_KIRO && printf ' Kiro'
$DO_ANTIGRAVITY && printf ' Antigravity'
printf '\n'
printf 'Camadas: skills, guidelines'
$DO_AGENTS && printf ', subagentes'
$DO_HOOKS && printf ', hooks'
$DO_UB_TOOLS && printf ', ferramentas do ub-mode'
printf '\n'
$DRY_RUN && echo "(modo dry-run: nada será alterado de fato)"
echo

# Setup writes to ~/.claude and ~/.codex. A client started with another
# config folder would not read these copies.
warn_config_dir() {
  local name="$1" value="$2" expected="$3"
  if [ -n "$value" ] && [ "${value%/}" != "$expected" ]; then
    printf 'Aviso: %s=%s, mas o setup grava em %s; com essa variável, o cliente lê outro diretório.\n\n' \
      "$name" "$value" "$expected" >&2
  fi
}
$DO_CLAUDE && warn_config_dir CLAUDE_CONFIG_DIR "${CLAUDE_CONFIG_DIR:-}" "$HOME/.claude"
$DO_CODEX && warn_config_dir CODEX_HOME "${CODEX_HOME:-}" "$HOME/.codex"

if [ "$PLUGINS_MODE" = ask ]; then
  PLUGINS_MODE=no
  if ! $DRY_RUN && [ -t 0 ]; then
    if read -rp "Instalar os plugins dos aplicativos selecionados? [y/N]: " answer &&
       [[ "$answer" =~ ^[Yy]$ ]]; then
      PLUGINS_MODE=yes
    fi
  fi
fi

setup_failures=''

record_failure() {
  setup_failures+="$1 / $2 — $3"$'\n'
}

attempt_install() {
  local label="$1" dest="$2" diagnostic status
  shift 2

  # An if or || around the operation would disable errexit inside it.
  # Keep stdout live and collect stderr from a strict subshell for the summary.
  set +e
  {
    diagnostic="$({ set -e; "$@"; } 2>&1 >&3)"
    status=$?
  } 3>&1
  set -e

  if [ "$status" -ne 0 ]; then
    record_failure "$label" "$dest" "status $status${diagnostic:+ — $diagnostic}"
  elif [ -n "$diagnostic" ]; then
    printf '%s\n' "$diagnostic" >&2
  fi
}

# Check the nearest existing ancestor when a destination directory is missing.
check_install_directory() {
  local dir="${1:-/}" needs_write="${2:-false}"
  [[ "$dir" = /* ]] || dir="$PWD/$dir"
  while [[ ! -e "$dir" && ! -L "$dir" ]]; do
    dir="${dir%/*}"
    dir="${dir:-/}"
    needs_write=true
  done

  if [ ! -d "$dir" ]; then
    printf 'o caminho não é um diretório: %s\n' "$dir" >&2
    return 1
  fi
  if [ ! -x "$dir" ]; then
    printf 'diretório sem permissão de travessia: %s\n' "$dir" >&2
    return 1
  fi
  if $needs_write && [ ! -w "$dir" ]; then
    printf 'diretório sem permissão de escrita: %s\n' "$dir" >&2
    return 1
  fi
}

# Make staged operations exit through their cleanup traps on Bash 3.2.
exit_on_signal() {
  trap 'exit 130' INT
  trap 'exit 143' TERM
}

# Python 3.9+ runs the subagent and hook installers only. Without it, those
# two layers fail for each selected client; skills and guidelines still run.
python_problem=''
if $DO_AGENTS || $DO_HOOKS; then
  if ! command -v python3 >/dev/null 2>&1; then
    python_problem="python3 não encontrado no PATH; subagentes e hooks precisam de Python $PYTHON_MIN_MAJOR.$PYTHON_MIN_MINOR+ (ou use --no-agents --no-hooks)"
  elif ! python3 -I -B -c "import sys; sys.exit(sys.version_info[:2] < ($PYTHON_MIN_MAJOR, $PYTHON_MIN_MINOR))" >/dev/null 2>&1; then
    python_problem="$(python3 -I -B -c 'import sys; print("python3 " + sys.version.split()[0])' 2>/dev/null || echo python3) é anterior a $PYTHON_MIN_MAJOR.$PYTHON_MIN_MINOR; subagentes e hooks precisam de Python $PYTHON_MIN_MAJOR.$PYTHON_MIN_MINOR+ (ou use --no-agents --no-hooks)"
  fi
fi

# One real run per profile. File descriptor 9 holds the profile folder open
# and a helper takes flock() on it: python3 (any version), Perl's core Fcntl,
# or util-linux flock, whichever works first. All three lock the same open
# file description, so they exclude each other. The lock belongs to the
# physical folder (any path or TMPDIR reaches the same one), writes nothing
# and is released by the kernel when this shell exits, even after kill -9.
# Each helper exits 75 when the lock is busy. Vendor CLIs and the installers
# start without descriptor 9 (see run), so a background process they leave
# cannot keep the lock.
LOCK_PY='import errno, fcntl, sys
try:
    fcntl.flock(9, fcntl.LOCK_EX | fcntl.LOCK_NB)
except OSError as exc:
    sys.exit(75 if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN) else 1)'
LOCK_PL='use Fcntl qw(:flock); open(my $fh, "<&=", 9) or exit 1;
flock($fh, LOCK_EX | LOCK_NB) and exit 0; exit($!{EWOULDBLOCK} ? 75 : 1)'

# 0 locked, 75 busy, 1 no helper could lock. A helper that fails any other
# way (missing module, unsupported option) hands over to the next one.
lock_profile() {
  local helper status
  for helper in python3 perl flock; do
    command -v "$helper" >/dev/null 2>&1 || continue
    status=0
    case "$helper" in
      python3) python3 -I -B -c "$LOCK_PY" 2>/dev/null || status=$? ;;
      perl) perl -e "$LOCK_PL" 2>/dev/null || status=$? ;;
      flock) flock -n -E 75 9 2>/dev/null || status=$? ;;
    esac
    if [ "$status" -eq 0 ] || [ "$status" -eq 75 ]; then
      return "$status"
    fi
  done
  return 1
}

if ! $DRY_RUN; then
  lock_status=0
  if [ ! -d "$HOME" ] || [ ! -r "$HOME" ]; then
    printf 'Trava do perfil indisponível, nada foi alterado: HOME não é um diretório legível (%s).\n' "$HOME" >&2
    exit 1
  fi
  exec 9<"$HOME"
  lock_profile || lock_status=$?
  if [ "$lock_status" -eq 75 ]; then
    printf 'Outra execução do setup.sh está usando este perfil (%s), nada foi alterado. Rode de novo quando ela terminar.\n' "$HOME" >&2
    exit 1
  elif [ "$lock_status" -ne 0 ]; then
    printf 'Trava do perfil indisponível, nada foi alterado: nenhum de python3, perl ou flock conseguiu travar %s.\n' "$HOME" >&2
    exit 1
  fi
fi

# --- skills: one real copy per tool's user-scope skill directory ---

# True when the installed copy at $2 already matches the source at $1
# (ignoring the marker and the excluded noise).
same_content() {
  local src="$1" dest="$2"
  local args=(-rq -x "$MARKER")
  local e
  for e in "${COPY_EXCLUDES[@]}"; do args+=(-x "$e"); done
  diff "${args[@]}" "$src" "$dest" >/dev/null 2>&1
}

back_up_skill() {
  local dest="$1" base candidate index=0
  base="$dest.bak-$(date +%s)"
  candidate="$base"
  while [ -e "$candidate" ] || [ -L "$candidate" ]; do
    index=$((index + 1))
    candidate="$base-$index"
  done
  mv "$dest" "$candidate"
}

copy_skill() (
  local dest_root="$1" name="$2"
  local dest="$dest_root/$name"
  local src="$SKILLS_DIR/$name"

  # Decide first, act (or just report) after, so --dry-run shows the same
  # answer the real run acts on.
  local action verb="instalado"
  if [ -L "$dest" ]; then
    # Older versions of this script installed symlinks. A link that points at
    # this repo is just a pointer, so removing it loses nothing; a link that
    # points anywhere else is someone else's and gets moved aside.
    if [ "$(readlink "$dest")" = "$src" ]; then
      action="relink"; verb="convertido de link para cópia"
    else
      action="backup"
      echo "  ! $name: link antigo aponta para outro lugar, será movido para backup"
    fi
  elif [ -d "$dest" ]; then
    if [ -f "$dest/$MARKER" ]; then
      if same_content "$src" "$dest"; then
        echo "  = $name (já instalado, sem mudanças)"
        return
      fi
      action="update"; verb="atualizado"
    else
      action="backup"
      echo "  ! $name: já existe uma pasta que não foi instalada por este script, será movida para backup"
    fi
  elif [ -e "$dest" ]; then
    action="backup"
    echo "  ! $name: já existe algo que não é pasta, será movido para backup"
  else
    action="install"
  fi

  check_install_directory "$dest_root" true
  if [ "$action" = update ]; then
    # A nonempty directory needs write and search access to remove its children.
    local directory
    find "$dest" -type d ! -empty -print0 |
      while IFS= read -r -d '' directory; do
        check_install_directory "$directory" true
      done
  fi
  if $DRY_RUN; then
    case "$action" in
      install) printf '  [dry-run] %s: instalar (de %s)\n' "$name" "$src" ;;
      update)  printf '  [dry-run] %s: atualizar, o conteúdo mudou (de %s)\n' "$name" "$src" ;;
      relink)  printf '  [dry-run] %s: converter link antigo em cópia (de %s)\n' "$name" "$src" ;;
      backup)  printf '  [dry-run] %s: mover o que está lá para backup e instalar (de %s)\n' "$name" "$src" ;;
    esac
    return
  fi

  # Prepare the whole managed copy before moving the existing skill.
  local e
  # The EXIT trap can outlive local variables inside a Bash 3.2 substitution.
  skill_staging="$(mktemp -d "$dest_root/.install.XXXXXXXX")"
  trap 'rm -rf "$skill_staging"' EXIT
  exit_on_signal
  cp -Rp "$src" "$skill_staging/$name"
  for e in "${COPY_EXCLUDES[@]}"; do
    find "$skill_staging/$name" -name "$e" -prune -exec rm -rf {} +
  done
  printf '%s\n' "$src" > "$skill_staging/$name/$MARKER"

  case "$action" in
    relink) rm "$dest" ;;
    update) rm -rf "$dest" ;;
    backup) back_up_skill "$dest" ;;
  esac
  mv "$skill_staging/$name" "$dest"
  echo "  + $name: $verb (de $src)"
)

install_skills_for() {
  local label="$1" dest_root="$2" output name skill_path
  echo "== Skills: $label ($dest_root) =="
  if output="$(
    {
      if $DRY_RUN; then
        check_install_directory "$dest_root" || exit
      fi
      run mkdir -p "$dest_root"
    } 2>&1
  )"; then
    [ -z "$output" ] || printf '%s\n' "$output"
  else
    record_failure "$label" "$dest_root" "falha ao criar o diretório de skills (status $?)${output:+ — $output}"
    echo
    return
  fi
  for skill_path in "$SKILLS_DIR"/*/; do
    [ -f "$skill_path/SKILL.md" ] || continue
    name="$(basename "$skill_path")"
    attempt_install "$label" "$dest_root/$name" copy_skill "$dest_root" "$name"
  done
  echo
}

$DO_CLAUDE && install_skills_for "Claude Code" "$HOME/.claude/skills"
$DO_CODEX  && install_skills_for "Codex"       "$HOME/.agents/skills"
$DO_KIRO   && install_skills_for "Kiro"        "$HOME/.kiro/skills"
$DO_ANTIGRAVITY && install_skills_for "Antigravity" "$HOME/.gemini/config/skills"

# --- guidelines: one marker-delimited block per tool's global instruction file ---

copy_text_with_final_newline() {
  local lines
  cat "$1"
  if [ -s "$1" ]; then
    lines="$(tail -c 1 "$1" | wc -l)"
    if [ "$lines" -eq 0 ]; then
      printf '\n'
    fi
  fi
}

# The exact text that goes between the markers: a source pointer (same role as
# the .installed-from marker for skills) followed by the guidelines themselves.
guidelines_block() {
  printf '%s\n' "$G_START"
  printf '<!-- source: %s. Installed by setup.sh; edit the source, then re-run. -->\n' "$GUIDELINES_SRC"
  copy_text_with_final_newline "$GUIDELINES_SRC"
  printf '%s' "$G_END"
}

guidelines_bounds() {
  # BSD awk stops at a NUL byte. Substitute an inert byte for the scan to
  # keep offsets accurate. The output is assembled from the original file.
  LC_ALL=C tr '\000' '\001' < "$1" |
  LC_ALL=C awk -v s="$G_START" -v e="$G_END" '
    function invalid(reason) {
      print reason > "/dev/stderr"
      failed = 1
      exit 1
    }
    {
      line = $0
      sub(/\r$/, "", line)
      if (index(line, s) || index(line, e)) {
        if (line != s && line != e) invalid("marcador embutido em outra linha")
        if (line == s) {
          if (opened) invalid("marcador de abertura repetido")
          opened = 1
          first = offset + 0
        } else {
          if (!opened || closed) invalid("marcador de fechamento fora de ordem ou repetido")
          closed = 1
          last = offset + length(e)
        }
      }
      offset += length($0) + 1
    }
    END {
      if (failed) exit 1
      if (opened && !closed) invalid("marcador de abertura sem fechamento")
      if (closed) printf "%.0f %.0f\n", first, last
      else print "anexar"
    }'
}

guidelines_content() {
  local dest="$1" bounds="$2" first last
  case "$bounds" in
    criar)
      guidelines_block
      printf '\n'
      ;;
    anexar)
      copy_text_with_final_newline "$dest"
      printf '\n'
      guidelines_block
      printf '\n'
      ;;
    *)
      # The closing marker's original line ending belongs to the suffix.
      first="${bounds%% *}"
      last="${bounds#* }"
      if [ "$first" -gt 0 ]; then
        head -c "$first" "$dest"
      fi
      guidelines_block
      tail -c "+$((last + 1))" "$dest"
      ;;
  esac
}

compare_guidelines() {
  local comparison=0 diagnostic
  diagnostic="$(cmp - "$1" 2>&1 >/dev/null)" || comparison=$?
  # Let the producer finish even if cmp stops reading at the first difference.
  cat >/dev/null
  if [ "$comparison" -gt 1 ]; then
    printf 'falha ao comparar as guidelines%s\n' "${diagnostic:+ — $diagnostic}" >&2
    return "$comparison"
  fi
  printf '%s' "$comparison"
}

# Resolve the final symlink chain so publishing replaces the target file.
resolve_guidelines_target() {
  local path="$1" link
  while [[ -f "$path" && -L "$path" ]]; do
    # A sentinel keeps command substitution from trimming a filename's newline.
    link="$(readlink -n "$path" && printf '.')" || return
    link="${link%.}"
    case "$link" in
      /*) path="$link" ;;
      *) path="${path%/*}/$link" ;;
    esac
  done
  printf '%s.' "$path"
}

guidelines_metadata() {
  stat -c '%h %a %u:%g' "$1" 2>/dev/null || stat -f '%l %Mp%Lp %u:%g' "$1"
}

guidelines_identity() {
  stat -c '%d:%i' "$1" 2>/dev/null || stat -f '%d:%i' "$1"
}

# Refuse to publish over a file that changed since setup read it ($2 is the
# private snapshot the new content was built from, empty for a new file).
check_guidelines_unchanged() {
  local target="$1" snapshot="$2" identity="$3"
  if [ -z "$snapshot" ]; then
    if [ -e "$target" ] || [ -L "$target" ]; then
      printf 'o arquivo foi criado por outro processo durante a execução, nada foi gravado: %s\n' "$target" >&2
      return 1
    fi
    return 0
  fi
  if [ ! -f "$target" ] || [ "$(guidelines_identity "$target")" != "$identity" ] ||
     ! cmp -s "$snapshot" "$target"; then
    printf 'o arquivo mudou durante a execução, nada foi gravado: %s\n' "$target" >&2
    return 1
  fi
}

publish_guidelines() (
  local target="$1" content="$2" metadata="$3" snapshot="$4" identity="$5"
  local parent="${target%/*}/" mode prepared_metadata
  mkdir -p "$parent"
  guidelines_staging="$(umask 077 && mktemp -d "${parent}.guidelines.XXXXXXXX")"
  guidelines_candidate="$guidelines_staging/${target##*/}"
  # A macOS ACL copied from the original can deny deletion of the staging file.
  trap 'if ! rm -rf "$guidelines_staging" 2>/dev/null; then
    chmod -N "$guidelines_candidate" 2>/dev/null || :
    rm -rf "$guidelines_staging"
  fi' EXIT
  exit_on_signal

  if [ -n "$metadata" ]; then
    cp -p "$target" "$guidelines_candidate"
  fi
  cat "$content" > "$guidelines_candidate"
  if [ -n "$metadata" ]; then
    mode="${metadata#* }"
    chmod "${mode%% *}" "$guidelines_candidate"
    prepared_metadata="$(guidelines_metadata "$guidelines_candidate")"
    if [ "${prepared_metadata#* }" != "${metadata#* }" ]; then
      printf 'falha ao preservar o modo, o proprietário e o grupo do arquivo: %s\n' "$target" >&2
      return 1
    fi
  fi
  check_guidelines_unchanged "$target" "$snapshot" "$identity"
  mv -f "$guidelines_candidate" "$parent"
)

update_guidelines() (
  local dest="$1"
  local bounds=criar
  if [ -f "$dest" ]; then
    bounds="$(guidelines_bounds "$dest")"
  elif [ -e "$dest" ] || [ -L "$dest" ]; then
    printf 'destino das guidelines não é um arquivo regular\n' >&2
    return 1
  fi

  local action verb
  case "$bounds" in
    criar)  action="criar o arquivo"; verb="instalado" ;;
    anexar) action="anexar ao final"; verb="anexado ao final"
      echo "  ! $dest já existe e não tem o bloco de guidelines: o bloco será anexado ao final do arquivo, o conteúdo atual fica como está"
      ;;
    *)      action="substituir o bloco existente"; verb="atualizado" ;;
  esac

  local comparison=1
  if [ "$bounds" != criar ]; then
    comparison="$(set -e; guidelines_content "$dest" "$bounds" | compare_guidelines "$dest")"
  fi

  if [ "$comparison" -eq 0 ]; then
    echo "  = guidelines (já instalado, sem mudanças)"
    return
  fi

  local target="$dest" metadata=''
  if [ "$bounds" != criar ]; then
    target="$(resolve_guidelines_target "$dest")"
    target="${target%.}"
    if [ ! -w "$target" ]; then
      printf 'arquivo sem permissão de escrita: %s\n' "$target" >&2
      return 1
    fi
    metadata="$(guidelines_metadata "$target")"
    if [ "${metadata%% *}" -gt 1 ]; then
      # Renaming over this path would detach it from the other hard links.
      printf 'o arquivo tem múltiplos hard links e não pode ser substituído: %s\n' "$target" >&2
      return 1
    fi
  fi
  check_install_directory "${target%/*}" true
  if $DRY_RUN; then
    printf '  [dry-run] guidelines -> %s (%s)\n' "$dest" "$action"
  else
    guidelines_tmp="$(umask 077 && mktemp "${TMPDIR:-/tmp}/project-guidelines.XXXXXXXX")"
    guidelines_snapshot=''
    trap 'rm -f "$guidelines_tmp" ${guidelines_snapshot:+"$guidelines_snapshot"}' EXIT
    exit_on_signal
    local source="$dest" identity=''
    if [ "$bounds" != criar ]; then
      # Build the update from one private copy, so a concurrent edit is
      # detected before publishing instead of being merged halfway.
      guidelines_snapshot="$(umask 077 && mktemp "${TMPDIR:-/tmp}/project-guidelines.XXXXXXXX")"
      identity="$(guidelines_identity "$target")"
      cat "$target" > "$guidelines_snapshot"
      bounds="$(guidelines_bounds "$guidelines_snapshot")"
      source="$guidelines_snapshot"
    fi
    guidelines_content "$source" "$bounds" > "$guidelines_tmp"
    publish_guidelines "$target" "$guidelines_tmp" "$metadata" "$guidelines_snapshot" "$identity"
    echo "  + guidelines: $verb (de $GUIDELINES_SRC)"
  fi
)

install_guidelines() {
  local label="$1" dest="$2"
  echo "== Guidelines: $label ($dest) =="
  attempt_install "$label" "$dest" update_guidelines "$dest"
  echo
}

$DO_CLAUDE && install_guidelines "Claude Code" "$HOME/.claude/rules/project-guidelines.md"
$DO_CODEX  && install_guidelines "Codex"       "$HOME/.codex/AGENTS.md"
$DO_KIRO   && install_guidelines "Kiro"        "$HOME/.kiro/steering/project-guidelines.md"
$DO_ANTIGRAVITY && install_guidelines "Antigravity" "$HOME/.gemini/AGENTS.md"

# --- subagents and hooks: Python installers that merge managed entries ---

# -I: no PYTHON* variables, user site or current folder on sys.path.
# -B: no __pycache__ in this checkout, so --dry-run writes nothing.
run_python_installer() {
  local script="$1"
  shift
  if $DRY_RUN; then
    set -- "$@" --dry-run
  fi
  python3 -I -B "$REPO_ROOT/$script" --home "$HOME" "$@" 9<&- | sed 's/^/  /'
}

install_agents_for() {
  local label="$1" client="$2" dest="$HOME/$3"
  echo "== Subagentes: $label ($dest) =="
  if [ -n "$python_problem" ]; then
    record_failure "$label" "$dest" "$python_problem"
  else
    attempt_install "$label" "$dest" run_python_installer scripts/install_agents.py --client "$client"
  fi
  echo
}

if $DO_AGENTS; then
  $DO_CLAUDE && install_agents_for "Claude Code" claude .claude/agents
  $DO_CODEX  && install_agents_for "Codex"       codex  .codex/agents
  $DO_KIRO   && install_agents_for "Kiro"        kiro   .kiro/agents
  $DO_ANTIGRAVITY && install_agents_for "Antigravity" antigravity .gemini/config/agents
fi

# Hooks: one install_hooks.py --per-client call for every selected client.
# Publish shared scripts once, then each accepted client's hook file.
# Update installed.json last, keeping earlier registrations on a failed retry.
hook_label() {
  case "$1" in
    claude) printf 'Claude Code' ;;
    codex) printf 'Codex' ;;
    kiro) printf 'Kiro' ;;
    antigravity) printf 'Antigravity' ;;
  esac
}

hook_file() {
  case "$1" in
    claude) printf '%s' "$HOME/.claude/settings.json" ;;
    codex) printf '%s' "$HOME/.codex/hooks.json" ;;
    kiro) printf '%s' "$HOME/.kiro/hooks/gonzales-harness-profile.json" ;;
    antigravity) printf '%s' "$HOME/.gemini/config/hooks.json" ;;
  esac
}

install_hooks_selected() {
  local clients='' args=(--per-client) client line other='' diagnostic status
  local shared="$HOME/.local/share/gonzales-harness/hooks"
  $DO_CLAUDE && clients="$clients claude"
  $DO_CODEX && clients="$clients codex"
  $DO_KIRO && clients="$clients kiro"
  $DO_ANTIGRAVITY && clients="$clients antigravity"
  echo "== Hooks:$clients ($shared) =="
  for client in $clients; do
    if [ -n "$python_problem" ]; then
      record_failure "$(hook_label "$client")" "$(hook_file "$client")" "$python_problem"
    fi
    args+=(--client "$client")
  done
  if [ -n "$python_problem" ]; then
    echo
    return
  fi

  set +e
  {
    diagnostic="$({ set -e; run_python_installer hooks/install_hooks.py "${args[@]}"; } 2>&1 >&3)"
    status=$?
  } 3>&1
  set -e
  while IFS= read -r line; do
    case "$line" in
      'refused ['*']: '*)
        client="${line#refused [}"
        client="${client%%]*}"
        record_failure "$(hook_label "$client")" "$(hook_file "$client")" "status $status — ${line#*]: }"
        ;;
      ?*) other="$other$line"$'\n' ;;
    esac
  done <<< "$diagnostic"
  if [ "$status" -ne 0 ] && { [ -n "$other" ] || [ -z "$diagnostic" ]; }; then
    record_failure "Hooks" "$shared" "status $status${other:+ — ${other%$'\n'}}"
  elif [ "$status" -eq 0 ] && [ -n "$other" ]; then
    printf '%s' "$other" >&2
  fi
  echo
}

if $DO_HOOKS; then
  install_hooks_selected
fi

if $DO_UB_TOOLS; then
  echo "== Ferramentas do ub-mode ($HOME/.local/share/ub-mode) =="
  if command -v python3 >/dev/null 2>&1; then
    attempt_install "ub-mode" "$HOME/.local/share/ub-mode" run_python_installer scripts/install_ub_tools.py
  else
    record_failure "ub-mode" "$HOME/.local/share/ub-mode" "python3 3.11+ não encontrado no PATH"
  fi
  echo
fi

# --- optional catalog packages ---
antigravity_install_failed=false

install_plugin() {
  local app="$1" id="$2"
  shift 2
  if run "$@"; then
    $DRY_RUN || printf '  + %s / %s\n' "$app" "$id"
  else
    record_failure "$app" "$id" "falha na instalação (status $?)"
    if [ "$app" = Antigravity ]; then
      antigravity_install_failed=true
    fi
  fi
}

install_marketplace_plugins() {
  local app="$1" cli="$2" market="$3" source="$4" id
  shift 4
  local register=("$cli" plugin marketplace add "$source")
  if [ "$cli" = claude ]; then
    register+=(--scope user)
  fi
  if ! run "${register[@]}"; then
    for id in "$@"; do
      record_failure "$app" "$id" "falha ao registrar o marketplace $market ($source)"
    done
    return
  fi
  for id in "$@"; do
    if [ "$cli" = claude ]; then
      install_plugin "$app" "$id" claude plugin install "$id@$market" --scope user -y
    else
      install_plugin "$app" "$id" codex plugin add "$id@$market"
    fi
  done
}

install_claude_plugins() {
  echo "== Plugins: Claude Code =="
  install_marketplace_plugins "Claude Code" claude claude-plugins-official anthropics/claude-plugins-official \
    code-review context7 frontend-design playwright ralph-loop superdesign superpowers terraform
  echo
}

install_codex_plugins() {
  echo "== Plugins: Codex =="
  install_plugin Codex superpowers codex plugin add superpowers@openai-api-curated
  install_marketplace_plugins Codex codex claude-plugins-official anthropics/claude-plugins-official \
    code-review context7 frontend-design playwright ralph-loop terraform
  install_marketplace_plugins Codex codex superdesign superdesigndev/superdesign-skill superdesign
  echo
}

install_antigravity_plugins() {
  local id unavailable=''
  echo "== Plugins: Antigravity =="
  if ! $DRY_RUN && ! { command -v agy >/dev/null &&
    agy plugin --help 2>&1 9<&- | grep -E '^[[:space:]]*install[[:space:]]' >/dev/null; }; then
    unavailable="agy plugin install indisponível. Consulte o catálogo do Antigravity."
  fi
  for id in context7 superpowers; do
    if [ -n "$unavailable" ]; then
      record_failure Antigravity "$id" "$unavailable"
    else
      install_plugin Antigravity "$id" agy plugin install "$id@antigravity-plugins-partners"
    fi
  done
  echo
}

install_kiro_plugins() {
  local id unavailable=''
  echo "== Powers: Kiro =="
  if ! $DRY_RUN && ! { command -v kiro-cli >/dev/null &&
    kiro-cli powers install --help >/dev/null 2>&1 9<&-; }; then
    unavailable="kiro-cli powers install indisponível. Abra Powers na IDE."
  fi
  for id in context7 terraform; do
    if [ -n "$unavailable" ]; then
      record_failure Kiro "$id" "$unavailable"
    else
      install_plugin Kiro "$id" kiro-cli powers install "$id"
    fi
  done
  echo
}

if [ "$PLUGINS_MODE" = yes ]; then
  $DO_CLAUDE && install_claude_plugins
  $DO_CODEX && install_codex_plugins
  $DO_ANTIGRAVITY && install_antigravity_plugins
  $DO_KIRO && install_kiro_plugins
else
  echo "Plugins não instalados. Consulte docs/plugins.md#install-the-catalog-plugins."
  echo
fi

if [ -n "$setup_failures" ]; then
  printf 'Falhas na configuração\n%s' "$setup_failures" >&2
  if $antigravity_install_failed; then
    printf '%s\n' 'Confira o login no agy ou use o catálogo do Antigravity no App ou na IDE.' >&2
  fi
  exit 1
fi

echo "Pronto."
echo "Lembrete: skills, guidelines, subagentes e hooks globais são cópias. Depois de editar skills/, guidelines/, agents/ ou hooks/, rode ./setup.sh de novo para atualizá-los."
if $DO_HOOKS && $DO_CODEX && ! $DRY_RUN; then
  echo "Codex: revise e confie nos hooks em /hooks; cada mudança de definição pede nova revisão."
fi
echo "Sugestão não instalada automaticamente: o plugin 'humanizer' (blader/humanizer)."
echo "Comandos em docs/plugins.md#suggested-not-installed."

gate_tool_on_path() {
  local name found
  for name in "$@"; do
    found="$(command -v "$name" 2>/dev/null)" && [ -x "$found" ] && return 0
  done
  return 1
}

gates_without_tool=''
gate_tool_on_path crapper || gates_without_tool='complexidade (crapper)'
gate_tool_on_path dryer jscpd || gates_without_tool="${gates_without_tool:+$gates_without_tool, }duplicação (dryer ou jscpd)"
gate_tool_on_path mutator || gates_without_tool="${gates_without_tool:+$gates_without_tool, }mutação (mutator)"
if [ -n "$gates_without_tool" ]; then
  echo "Gates do ub-mode sem ferramenta no PATH: $gates_without_tool."
  echo "Sem ferramenta, o ub-mode aplica esses gates por revisão, sem medição, salvo se o projeto tiver a sua."
  echo "Como instalar: docs/plugins.md#install-the-gate-tools."
fi
