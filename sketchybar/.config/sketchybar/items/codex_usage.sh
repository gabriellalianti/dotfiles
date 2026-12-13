#!/usr/bin/env bash

sketchybar --add item codex_usage right \
           --set codex_usage icon=":openai:" \
                 icon.font="sketchybar-app-font:Regular:12.0" \
                 icon.background.drawing=on \
                 icon.background.color="$BLUE" \
                 icon.color="$ICON_DARK_COLOR" \
                 background.drawing=on \
                 label="— │ —" \
                 label.color="$INACTIVE_COLOR" \
                 popup.background.color="$POPUP_BACKGROUND" \
                 popup.background.corner_radius=8 \
                 popup.align=center \
                 update_freq=300 \
                 script="$CONFIG_DIR/plugins/codex_usage.py" \
                 click_script='/opt/homebrew/bin/sketchybar --set codex_usage popup.drawing=toggle' \
           --subscribe codex_usage system_woke \
           --add item codex_usage.short popup.codex_usage \
           --set codex_usage.short icon.drawing=off label="5-hour: —" label.color="$INACTIVE_COLOR" \
           --add item codex_usage.weekly popup.codex_usage \
           --set codex_usage.weekly icon.drawing=off label="Weekly: —" label.color="$INACTIVE_COLOR"
