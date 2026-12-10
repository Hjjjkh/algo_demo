@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

rem ============================================================
rem 算法演示系统 - Windows exe 一键构建脚本
rem 用法：
rem   scripts\build_exe.bat onedir    构建目录版（默认）
rem   scripts\build_exe.bat onefile   构建单文件版
rem 说明：请在本机 Windows 的 CMD 中运行；本脚本不会在云端执行。
rem ============================================================

set "SCRIPT_DIR=%~dp0"
set "PROJECT_ROOT=%SCRIPT_DIR%.."
pushd "%PROJECT_ROOT%" || goto :fail

set "BUILD_MODE=%~1"
if "%BUILD_MODE%"=="" set "BUILD_MODE=onedir"

if /I "%BUILD_MODE%"=="onedir" (
    set "ALGO_ONEFILE=0"
) else if /I "%BUILD_MODE%"=="onefile" (
    set "ALGO_ONEFILE=1"
) else (
    echo [错误] 未知构建模式：%BUILD_MODE%
    echo        仅支持 onedir 或 onefile。
    goto :fail
)

set "VENV_DIR=%PROJECT_ROOT%\.venv-build"
set "PYTHON=%VENV_DIR%\Scripts\python.exe"

echo ============================================================
echo 构建模式：%BUILD_MODE%
echo 项目目录：%PROJECT_ROOT%
echo ============================================================

rem ---------- 1. 创建虚拟环境 ----------
if not exist "%PYTHON%" (
    echo [1/6] 创建虚拟环境 .venv-build ...
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [错误] 创建虚拟环境失败，请确认已安装 Python 3.10+ 并加入 PATH。
        goto :fail
    )
) else (
    echo [1/6] 复用已有虚拟环境 .venv-build
)

rem ---------- 2. 安装 PyInstaller ----------
echo [2/6] 安装/升级 PyInstaller ...
"%PYTHON%" -m pip install --upgrade pip >nul
"%PYTHON%" -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo [错误] PyInstaller 安装失败，请检查网络或 pip 源。
    goto :fail
)

rem ---------- 3. 运行全部单元测试（失败则中止） ----------
echo [3/6] 运行单元测试（失败将中止构建）...
"%PYTHON%" -m unittest discover -s tests -v
if errorlevel 1 (
    echo [错误] 单元测试未通过，已中止构建。
    goto :fail
)

rem ---------- 4. 执行 PyInstaller 构建 ----------
echo [4/6] 开始构建（ALGO_ONEFILE=%ALGO_ONEFILE%）...
if exist "%PROJECT_ROOT%\dist" rmdir /S /Q "%PROJECT_ROOT%\dist"
"%PYTHON%" -m PyInstaller --clean --noconfirm build\algo_demo.spec
if errorlevel 1 (
    echo [错误] PyInstaller 构建失败，请查看上方日志。
    goto :fail
)

rem ---------- 5. 复制产物到 release ----------
echo [5/6] 复制产物到 release\ ...
if not exist "%PROJECT_ROOT%\release" mkdir "%PROJECT_ROOT%\release"
if exist "%PROJECT_ROOT%\release\*" del /Q /S "%PROJECT_ROOT%\release\*" >nul 2>&1
for /D %%D in ("%PROJECT_ROOT%\dist\*") do (
    if exist "%%D\*.exe" xcopy /E /I /Y "%%D" "%PROJECT_ROOT%\release\%%~nxD" >nul
)
for %%F in ("%PROJECT_ROOT%\dist\*.exe") do (
    copy /Y "%%F" "%PROJECT_ROOT%\release\" >nul
)

rem ---------- 6. 生成 SHA256 校验文件（certutil） ----------
echo [6/6] 生成 SHA256 校验文件 ...
set "HASH_FILE=%PROJECT_ROOT%\release\SHA256.txt"
if exist "%HASH_FILE%" del /Q "%HASH_FILE%"
for /R "%PROJECT_ROOT%\release" %%F in (*.exe) do (
    echo 文件：%%~nxF>>"%HASH_FILE%"
    certutil -hashfile "%%F" SHA256 | findstr /V /C:"hash" /C:"CertUtil">>"%HASH_FILE%"
    echo.>>"%HASH_FILE%"
)
echo SHA256 校验文件已生成：%HASH_FILE%

echo ============================================================
echo 构建完成，产物位于：%PROJECT_ROOT%\release
echo 请先自行双击运行 exe，确认四个页签与“单元测试”页 44 项通过。
echo ============================================================
popd
endlocal
exit /b 0

:fail
echo.
echo 构建失败，请根据上方提示排查后重试。
popd
endlocal
exit /b 1
