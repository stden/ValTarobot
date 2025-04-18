#!/usr/bin/env bash
cd /srv/ValTarobot
git pull 
sudo systemctl restart bot.service
sudo systemctl status bot.service

