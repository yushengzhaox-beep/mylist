@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 直播源更新

if not exist ".source.txt" (
  echo.
  echo  [!] 缺少 .source.txt
  echo      请在本目录新建一个文本文件 .source.txt，把直播源地址写进去（一行）
  echo.
  pause
  exit /b 1
)

set /p SRCURL=<.source.txt
if "%SRCURL%"=="" (
  echo  [!] .source.txt 是空的
  pause
  exit /b 1
)

if not exist ".work" mkdir ".work"
cd .work

echo [1/4] 下载直播源...
curl -sS -L --max-time 90 -A "VLC/3.0.20 LibVLC/3.0.20" -o source.m3u "%SRCURL%"
if errorlevel 1 ( echo  [!] 下载失败，检查网络或源地址 & pause & exit /b 1 )
for %%A in (source.m3u) do echo       已获取 %%~zA 字节

echo [2/4] 结构解析...
python ..\tools\parse_m3u.py source.m3u report.csv
if errorlevel 1 ( echo  [!] 解析失败 & pause & exit /b 1 )

echo [3/4] 可用性探测（约 1 分钟）...
python ..\tools\probe3.py
if errorlevel 1 ( echo  [!] 探测失败 & pause & exit /b 1 )

echo [4/4] 解码验证（约 1 分钟）...
python ..\tools\verify2.py
if errorlevel 1 ( echo  [!] 验证失败 & pause & exit /b 1 )

python ..\tools\summary.py
if not exist clean.m3u ( echo  [!] 未生成 clean.m3u & pause & exit /b 1 )

copy /Y clean.m3u ..\live.m3u >nul
cd ..

for /f %%C in ('findstr /c:"#EXTINF" live.m3u ^| find /c /v ""') do set CH=%%C
echo.
echo  完成：live.m3u 共 %CH% 个频道
echo.

git add live.m3u
git commit -m "update live.m3u (%CH% channels)" 
if errorlevel 1 (
  echo  没有变化，跳过提交
) else (
  git push
  if errorlevel 1 ( echo  [!] 推送失败，检查 git 认证或网络 )
)

echo.
echo  已推送。播放器会在下次自动更新时拉到新列表。
pause
