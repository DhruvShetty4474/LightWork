#!/bin/bash
# The voices nobody ever sees: made from recordings already in the game, set far off among the trees or behind a wall.
#   tools/audio/make_unease.sh      (from the project folder, needs ffmpeg)
set -e
v=assets/audio/voices; out=assets/audio/sfx
ff() { ffmpeg -v error -y "$@"; }
end="aresample=44100,loudnorm=I=-21:TP=-3,aresample=44100"
# far <name> <recording>: across a valley, words only just there
far() { ff -i "$v/$2.wav" -af "aresample=44100,highpass=f=240,lowpass=f=1500,atempo=0.92,apad=pad_dur=1.8,aecho=0.7:0.75:110|240|410|630:0.5|0.38|0.27|0.17,$end" -ac 1 "$out/$1.wav"; }
# talk <name> <a> <b> <c>: a conversation next door. The rhythm of speech, and none of the words
talk() { ff -i "$v/$2.wav" -i "$v/$3.wav" -i "$v/$4.wav" -filter_complex "[0]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur=0.7[a];[1]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur=1.1[b];[2]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur=0.6[c];[a][b][c]concat=n=3:v=0:a=1,lowpass=f=430,lowpass=f=520,aecho=0.8:0.6:28|47:0.4|0.25,$end" -ac 1 "$out/$1.wav"; }
near() { ff -i "$v/$2.wav" -af "aresample=44100,highpass=f=500,lowpass=f=5200,atempo=0.9,afade=t=in:d=0.25,$end" -ac 1 "$out/$1.wav"; }
far woods_voice_1 wet_child/where_are_you
far woods_voice_2 reader_4441/its_beastly_cold
far woods_voice_3 reader_1867/ive_been_here_for_some_time
far woods_voice_4 reader_4214/i_i_must_go_right_home
far woods_voice_5 reader_5678/what_was_that
far woods_voice_6 reader_2416/well_its_about_time
far woods_voice_7 reader_83/good_bye_good_bye
far woods_voice_8 the_hum/counting
talk room_murmur_1 reader_118/i_slept_like_a_top_last_night reader_5678/and_is_there_any_other_news reader_1867/is_that_right
talk room_murmur_2 reader_4195/do_you_know_youre_ten_minutes_late reader_2416/its_safe_enough reader_4195/all_right_well_go_then
talk room_murmur_3 reader_1578/i_hope_it_looked_all_right reader_4441/i_hardly_slept_a_wink reader_4214/she_is_very_well_thank_you
near near_whisper_1 long_arm/hopeless_case
near near_whisper_2 long_arm/whats_this_guy_up_to
near near_whisper_3 long_arm/mystery_follows_the_fool
i=1
for step in step_wood_1 step_wood_2 step_wood_3; do
	ff -i "$out/$step.wav" -af "aresample=44100,asetrate=88200,aresample=44100,highpass=f=900,afade=t=out:st=0.05:d=0.14,atrim=0:0.2,volume=6dB,apad=pad_dur=0.5,aecho=0.8:0.5:70|150:0.25|0.12" -ac 1 "$out/twig_$i.wav"; i=$((i + 1))
done
