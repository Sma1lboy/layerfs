#!/bin/bash
# clean.sh cmd... : run with none of this agent session's own variables
exec env -i HOME=$HOME USER=$USER LOGNAME=$USER SHELL=/bin/zsh LANG=en_US.UTF-8 TERM=xterm-256color TMPDIR=$(getconf DARWIN_USER_TEMP_DIR) PATH=$HOME/.bun/bin:$HOME/.nvm/versions/node/v22.23.2/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin "$@"
