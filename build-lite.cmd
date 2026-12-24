@echo off
setlocal
cd /d "%~dp0"
if defined VSCMD_VER goto :ready
set "LITE_VS=%ProgramFiles(x86)%\Microsoft Visual Studio\2022\BuildTools\Common7\Tools\VsDevCmd.bat"
if not exist "%LITE_VS%" goto :tools
call "%LITE_VS%" -no_logo -arch=x64 -host_arch=x64
if not defined VSCMD_VER goto :tools
:ready
cd /d "%~dp0"
for %%i in (cargo.exe lld-link.exe clang-cl.exe llvm-rc.exe nasm.exe protoc.exe) do (
    where.exe %%i >nul 2>&1
    if errorlevel 1 goto :tools
)
if not exist "%LIBCLANG_PATH%\libclang.dll" goto :tools
if not exist "%LK_CUSTOM_WEBRTC%\lib\webrtc.lib" goto :tools
if not defined CARGO_BUILD_JOBS set "CARGO_BUILD_JOBS=3"
if not defined CARGO_TARGET_DIR set "CARGO_TARGET_DIR=%CD%\target"
set "CARGO_PROFILE_FAST_CODEGEN_UNITS=16"
set "CARGO_PROFILE_FAST_INCREMENTAL=false"
set "CARGO_PROFILE_FAST_STRIP=symbols"
set "CARGO_NET_GIT_FETCH_WITH_CLI=true"
set "CARGO_ENCODED_RUSTFLAGS="
set "RUSTFLAGS=-C target-feature=+crt-static"
if "%USERPROFILE: =%"=="%USERPROFILE%" set "RUSTFLAGS=%RUSTFLAGS% --remap-path-prefix=%USERPROFILE%=C:\dev"
rem tract needs cl and MASM for its assembly. Map C++ __FILE__ paths with
rem clang-cl. HOST_CXX is cc-rs's native compiler selector, which leaves
rem FFmpeg's independent C compiler detection alone.
set "CC_x86_64_pc_windows_msvc="
set "CXX_x86_64_pc_windows_msvc="
set "CFLAGS_x86_64_pc_windows_msvc="
set "CXXFLAGS_x86_64_pc_windows_msvc="
set "HOST_CXX=clang-cl"
if "%USERPROFILE: =%"=="%USERPROFILE%" set "CXXFLAGS_x86_64_pc_windows_msvc=/clang:-ffile-prefix-map=%USERPROFILE%=C:\dev"
set "AWS_LC_SYS_CC=clang-cl"
set "YAPFAST_FFMPEG_MAP_ROOT=%USERPROFILE%"
set "YAPFAST_X264_MAP_ROOT=%USERPROFILE%"
if "%USERPROFILE: =%"=="%USERPROFILE%" set "AWS_LC_SYS_CFLAGS=/clang:-ffile-prefix-map=%USERPROFILE%=C:\dev"
if /i "%~1"=="check" goto :check
if /i "%~1"=="extended" goto :extended
set "FEATURES=desktop,discord"
set "OUTPUT=YapfastLite.exe"
if /i "%~1"=="fixture" (
    set "FEATURES=desktop,discord,lite-fixture"
    set "OUTPUT=YapfastLite-fixture.exe"
)
cargo build --profile fast --locked -p yapfast --bin yapfast --no-default-features --features %FEATURES%
if errorlevel 1 exit /b 1
copy /y "%CARGO_TARGET_DIR%\fast\yapfast.exe" "%~dp0%OUTPUT%" >nul
if errorlevel 1 exit /b 1
echo Built %OUTPUT%
exit /b 0
:check
where.exe bun.exe >nul 2>&1
if errorlevel 1 goto :tools
if not exist "target" mkdir "target"
if not exist "target" exit /b 1
echo === Lite tests - dave ===
cargo test --locked --profile fast --jobs 2 -p yapfast-discord --lib -- --test-threads=2 dave::tests opus::tests
if errorlevel 1 exit /b 1
echo === Lite tests - calls ===
cargo test --locked --profile fast --jobs 2 -p yapfast-discord --test fake_server -- --ignored --test-threads=1 calls::calls_in_dms calls::call_reconnects_after_a_voice_server_restart calls::follows_the_call_across_rooms_and_clients calls::calls_and_goes_live calls::a_call_resumes_when_the_voice_server_goes_silent calls::a_terminated_call_does_not_resume calls::a_call_follows_a_move_to_another_voice_server calls::lists_who_the_voice_server_says_is_in_the_call
if errorlevel 1 exit /b 1
echo === Lite tests - core ===
cargo test --locked --profile fast --jobs 2 -p yapfast-core --lib -- --test-threads=2 lite::tests discord_text:: kept_pictures:: startup::tests
if errorlevel 1 exit /b 1
echo === Lite tests - iced ===
cargo test --locked --profile fast --jobs 2 -p yapfast-iced --lib -- --test-threads=2 lite_defaults animated::tests control_file::tests
if errorlevel 1 exit /b 1
echo === Lite tests - root ===
cargo test --locked --profile fast --jobs 2 -p yapfast --no-default-features --features desktop,discord --bin yapfast -- --test-threads=2 notify::tests tray::tests
if errorlevel 1 exit /b 1
exit /b 0
:extended
where.exe bun.exe >nul 2>&1
if errorlevel 1 goto :tools
if not exist "target" mkdir "target"
if not exist "target" exit /b 1
echo === Lite tests - ux ===
cargo test --locked --profile fast --jobs 2 -p yapfast-core --lib -- --test-threads=2 discord_audio::tests:: discord_voice::tests:: application::tests::calls:: application::tests::unread:: notification noise::tests:: push_to_talk::tests:: --skip discord_text::
if errorlevel 1 exit /b 1
echo === Lite tests - shell ===
cargo test --locked --profile fast --jobs 2 -p yapfast-iced --lib -- --test-threads=1 tests::shell:: notification tests::calls::undeafening tests::calls::push_to_talk tests::incoming_call layout::tray_icon
if errorlevel 1 exit /b 1
echo === Lite tests - recovery ===
cargo test --locked --profile fast --jobs 2 -p yapfast-discord --test fake_server -- --ignored --test-threads=1 calls::a_call_moves_while_resume_waits_for_an_answer calls::a_call_disconnected_from_voice_ends_after_the_grace calls::a_rate_limited_reconnect_does_not_retry calls::asks_again_when_address_discovery_is_lost
if errorlevel 1 exit /b 1
exit /b 0
:tools
echo See BUILD-LITE.md for the required build tools and paths.
exit /b 1
