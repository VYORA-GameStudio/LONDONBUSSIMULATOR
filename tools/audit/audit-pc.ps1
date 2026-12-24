# Auditoria de hardware para LONDON BUS SIMULATOR. Solo lee: no instala ni cambia nada.
# No recoge nombre de usuario, nombre del equipo, IP ni numeros de serie.
# Uso (PowerShell): powershell -ExecutionPolicy Bypass -File .\audit-pc.ps1
$ErrorActionPreference = 'Stop'
$os  = Get-CimInstance Win32_OperatingSystem
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$ram = (Get-CimInstance Win32_PhysicalMemory | Measure-Object Capacity -Sum).Sum

# Win32_VideoController.AdapterRAM no pasa de 4 GB; el registro guarda la VRAM real.
$class = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
$gpus = Get-ChildItem $class -ErrorAction SilentlyContinue |
  Where-Object { $_.PSChildName -match '^\d{4}$' } |
  ForEach-Object { Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue } |
  Where-Object { $_.DriverDesc } |
  ForEach-Object {
    $vram = $_.'HardwareInformation.qwMemorySize'
    '{0} | VRAM {1} | driver {2}' -f $_.DriverDesc, $(if ($vram) { '{0:N1} GB' -f ($vram / 1GB) } else { 'compartida o no declarada' }), $_.DriverVersion
  }

"Sistema : $($os.Caption) $($os.Version) $($os.OSArchitecture)"
"CPU     : $($cpu.Name.Trim()) | $($cpu.NumberOfCores) nucleos / $($cpu.NumberOfLogicalProcessors) hilos | $($cpu.MaxClockSpeed) MHz"
"RAM     : {0:N0} GB" -f ($ram / 1GB)
$gpus | Select-Object -Unique | ForEach-Object { "GPU     : $_" }
Get-PhysicalDisk -ErrorAction SilentlyContinue | ForEach-Object { "Disco   : {0} | {1:N0} GB" -f $_.MediaType, ($_.Size / 1GB) }
Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' | ForEach-Object { "Unidad  : {0} libre {1:N0} de {2:N0} GB" -f $_.DeviceID, ($_.FreeSpace / 1GB), ($_.Size / 1GB) }
Get-CimInstance Win32_VideoController | Where-Object CurrentHorizontalResolution | ForEach-Object { "Pantalla: {0}x{1} @ {2} Hz" -f $_.CurrentHorizontalResolution, $_.CurrentVerticalResolution, $_.CurrentRefreshRate }
$blender = Get-ChildItem "$env:ProgramFiles\Blender Foundation" -Filter blender.exe -Recurse -ErrorAction SilentlyContinue
"Blender : $(if ($blender) { ($blender | ForEach-Object { $_.Directory.Name }) -join ', ' } else { 'no encontrado en Archivos de programa' })"
