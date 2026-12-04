$avrdude = "C:\Users\TUFGaming\AppData\Local\Arduino15\packages\arduino\tools\avrdude\8.0.0-arduino1\bin\avrdude.exe"
$conf    = "C:\Users\TUFGaming\AppData\Local\Arduino15\packages\arduino\tools\avrdude\8.0.0-arduino1\etc\avrdude.conf"
$hex     = "C:\P\CosplayDad3D\arduino\Embercore_Fire2012\build\arduino.avr.micro\Embercore_Fire2012.ino.hex"

Write-Output "ARMED: Watching for Pro Micro on USB (up to 300 seconds)..."
$deadline = (Get-Date).AddSeconds(300)

while ((Get-Date) -lt $deadline) {
    $ports = [System.IO.Ports.SerialPort]::GetPortNames() | Where-Object { $_ -ne "COM1" }
    if ($ports) {
        $targetPort = $ports | Select-Object -First 1
        Write-Output "DETECTED PORT: $targetPort! Triggering bootloader / flashing..."
        Start-Sleep -Milliseconds 350

        # First try direct avr109 (if already in Caterina bootloader from RST double-tap)
        & $avrdude "-C$conf" -v -patmega32u4 -cavr109 "-P$targetPort" -b57600 -D "-Uflash:w:${hex}:i"
        if ($LASTEXITCODE -eq 0) {
            Write-Output "=== FLASH COMPLETE ON $targetPort! ==="
            exit 0
        }

        # Otherwise it's normal running sketch COM port -> use arduino-cli upload (does 1200bps reset automatically!)
        $cli = "C:\Users\TUFGaming\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
        & $cli upload -p $targetPort --fqbn arduino:avr:micro --input-dir "c:\P\CosplayDad3D\arduino\Embercore_Fire2012\build\arduino.avr.micro"
        if ($LASTEXITCODE -eq 0) {
            Write-Output "=== FLASH COMPLETE VIA ARDUINO-CLI ON $targetPort! ==="
            exit 0
        }
        Start-Sleep -Milliseconds 1000
    }
    Start-Sleep -Milliseconds 150
}

Write-Output "TIMEOUT: No USB serial port appeared within 300 seconds."
exit 1
