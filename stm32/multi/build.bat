@echo off
rem build.bat : builds the multi-agent firmware (all four processes and agents on one chip)
rem   .\build.bat         -> build\rlpid_multi.elf and rlpid_multi.bin
rem Same tools as stm32\build.bat: the ARM compiler inside STM32CubeIDE and ST's STM32CubeF4 package.
rem After new models (e.g. the pendulum's cs4.json) run first:  python stm32\multi\export_models_c.py
setlocal enabledelayedexpansion
cd /d "%~dp0"

set "CUBE_F4=%USERPROFILE%\STM32Cube\Repository\STM32Cube_FW_F4_V1.28.3"
set "GCC_BIN="
for /d %%D in ("C:\ST\STM32CubeIDE_*") do (
    for /d %%P in ("%%D\STM32CubeIDE\plugins\com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32*") do set "GCC_BIN=%%P\tools\bin"
)
if not defined GCC_BIN ( echo ARM compiler not found - install STM32CubeIDE in C:\ST & exit /b 1 )
if not exist "%CUBE_F4%\Drivers" ( echo STM32CubeF4 package not found at %CUBE_F4% & exit /b 1 )

set "HAL=%CUBE_F4%\Drivers\STM32F4xx_HAL_Driver"
set "CMSIS=%CUBE_F4%\Drivers\CMSIS"
set "OUT=build"
if not exist "%OUT%" mkdir "%OUT%"

set "SRC=main_multi.c hw_app.c hw_core.c hw_models.c ..\firmware\Src\syscalls.c "%CMSIS%\Device\ST\STM32F4xx\Source\Templates\system_stm32f4xx.c" "%CMSIS%\Device\ST\STM32F4xx\Source\Templates\gcc\startup_stm32f407xx.s""
for %%M in (hal hal_cortex hal_rcc hal_rcc_ex hal_gpio hal_pwr hal_pwr_ex hal_flash hal_flash_ex) do set "SRC=!SRC! "%HAL%\Src\stm32f4xx_%%M.c""

set "CPU=-mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard"
set "INC=-I. -I..\firmware\Inc -I"%HAL%\Inc" -I"%CMSIS%\Device\ST\STM32F4xx\Include" -I"%CMSIS%\Include""
set "LD=%CUBE_F4%\Projects\STM32F4-Discovery\Templates\STM32CubeIDE\STM32F407VGTX_FLASH.ld"

echo Building the multi-agent firmware ...
rem -ffp-contract=off: no fused multiply-add, so the chip computes exactly what verify_multi.py checked on the PC
"%GCC_BIN%\arm-none-eabi-gcc.exe" %CPU% -DSTM32F407xx -DUSE_HAL_DRIVER %INC% ^
    -O2 -std=gnu11 -Wall -ffp-contract=off -ffunction-sections -fdata-sections %SRC% ^
    -T"%LD%" --specs=nano.specs --specs=nosys.specs -Wl,--gc-sections ^
    -Wl,-Map=%OUT%\rlpid_multi.map -lm -o %OUT%\rlpid_multi.elf
if errorlevel 1 ( echo BUILD FAILED & exit /b 1 )
"%GCC_BIN%\arm-none-eabi-objcopy.exe" -O binary %OUT%\rlpid_multi.elf %OUT%\rlpid_multi.bin
"%GCC_BIN%\arm-none-eabi-size.exe" %OUT%\rlpid_multi.elf
echo Built %OUT%\rlpid_multi.elf - now run flash.bat
