# soar-lab: crea soar-wazuh y soar-victima (Ubuntu desatendido) e importa la Kali
$ErrorActionPreference = "Stop"
$vb = "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe"
$ho = "VirtualBox Host-Only Ethernet Adapter"
$dl = "$env:USERPROFILE\Downloads"

function VBox {
    $ErrorActionPreference = "Continue"   # VBoxManage escribe el progreso por stderr
    & $vb @args
    if ($LASTEXITCODE -ne 0) { throw "VBoxManage ha fallado: $args" }
}

# ---------- Comprobaciones previas (no cambian nada) ----------
if (-not (Test-Path $vb)) { throw "No encuentro VBoxManage en $vb" }
$iso = Get-ChildItem "$dl\ubuntu-24.04*live-server-amd64.iso" | Sort-Object Name | Select-Object -Last 1
$z = Get-ChildItem "$dl\kali-linux-*-virtualbox-amd64.7z" | Sort-Object Name | Select-Object -Last 1
if (-not $iso) { throw "Falta la ISO de Ubuntu Server 24.04 en $dl" }
if (-not $z) { throw "Falta el .7z de Kali en $dl" }
$existentes = (VBox list vms) -join "`n"
foreach ($n in "soar-wazuh", "soar-victima", "soar-kali") {
    if ($existentes -match "`"$n`"") { throw "Ya existe la VM '$n'. Borrala en VirtualBox y vuelve a ejecutar." }
}

$sec = Read-Host "Contrasena para el usuario 'leo' de las dos Ubuntu" -AsSecureString
$pass = (New-Object System.Net.NetworkCredential("", $sec)).Password
if ($pass.Length -lt 8) { throw "Usa al menos 8 caracteres" }
$passYaml = $pass.Replace("'", "''")

# ---------- Red host-only ----------
if (-not ((VBox list hostonlyifs) | Select-String $ho -SimpleMatch)) { VBox hostonlyif create }
$ifs = (VBox list hostonlyifs) -join "`n"
if ($ifs -notmatch "(?s)Name:\s+$([regex]::Escape($ho))\n.*?IPAddress:\s+(\d+\.\d+\.\d+)\.\d+") {
    throw "No puedo leer la IP del adaptador host-only"
}
$red = $Matches[1]

# ---------- Generador de la ISO de configuracion (CIDATA) ----------
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
public static class IsoWriter {
    public static void Save(object stream, string path, int blockSize, int blocks) {
        IStream s = (IStream)stream;
        byte[] buf = new byte[blockSize];
        IntPtr read = Marshal.AllocHGlobal(4);
        using (FileStream f = File.Create(path)) {
            while (blocks-- > 0) {
                s.Read(buf, blockSize, read);
                f.Write(buf, 0, Marshal.ReadInt32(read));
            }
        }
        Marshal.FreeHGlobal(read);
    }
}
'@

$base = ((VBox list systemproperties) | Select-String "^Default machine folder").Line -replace "^Default machine folder:\s+", ""

# ---------- Las dos Ubuntu ----------
$vms = @(
    @{ n = "soar-wazuh";   h = "wazuh";   c = 4; r = 8192; d = 61440; ip = 10 },
    @{ n = "soar-victima"; h = "victima"; c = 2; r = 2048; d = 25600; ip = 20 }
)

foreach ($vm in $vms) {
    $n = $vm.n
    VBox createvm --name $n --ostype Ubuntu_64 --register
    VBox modifyvm $n --cpus $vm.c --memory $vm.r --vram 16 --graphicscontroller vmsvga --ioapic on --boot1 disk --boot2 dvd --boot3 none --nic1 nat --nic2 intnet --intnet2 soarlab --nic3 hostonly --hostonlyadapter3 $ho

    $info = VBox showvminfo $n --machinereadable
    $mac = @{}
    foreach ($i in 1..3) {
        $raw = ($info | Select-String "^macaddress$i=").Line -replace '^.*="|"$', ''
        $mac[$i] = (($raw.ToLower() -split '(..)' | Where-Object { $_ }) -join ':')
    }

    $userData = @"
#cloud-config
autoinstall:
  version: 1
  locale: es_ES.UTF-8
  keyboard:
    layout: es
  storage:
    layout:
      name: direct
  ssh:
    install-server: true
    allow-pw: true
  network:
    version: 2
    ethernets:
      nat:
        match: {macaddress: "$($mac[1])"}
        dhcp4: true
      lab:
        match: {macaddress: "$($mac[2])"}
        addresses: [10.10.10.$($vm.ip)/24]
      host:
        match: {macaddress: "$($mac[3])"}
        addresses: [$red.$($vm.ip)/24]
  user-data:
    hostname: $($vm.h)
    timezone: Europe/Madrid
    users:
      - name: leo
        groups: [adm, sudo]
        shell: /bin/bash
        lock_passwd: false
        plain_text_passwd: '$passYaml'
"@

    $seed = "$base\$n\seed"
    New-Item -ItemType Directory -Force $seed | Out-Null
    [IO.File]::WriteAllText("$seed\user-data", $userData.Replace("`r`n", "`n"))
    [IO.File]::WriteAllText("$seed\meta-data", "instance-id: $n`n")

    $fs = New-Object -ComObject IMAPI2FS.MsftFileSystemImage
    $fs.FileSystemsToCreate = 3
    $fs.VolumeName = "CIDATA"
    $fs.Root.AddTree($seed, $false)
    $res = $fs.CreateResultImage()
    $seedIso = "$base\$n\seed.iso"
    [IsoWriter]::Save($res.ImageStream, $seedIso, $res.BlockSize, $res.TotalBlocks)
    Remove-Item -Recurse -Force $seed

    $disk = "$base\$n\$n.vdi"
    VBox createmedium disk --filename $disk --size $vm.d
    VBox storagectl $n --name SATA --add sata --controller IntelAhci --portcount 3
    VBox storageattach $n --storagectl SATA --port 0 --device 0 --type hdd --medium $disk
    VBox storageattach $n --storagectl SATA --port 1 --device 0 --type dvddrive --medium $iso.FullName
    VBox storageattach $n --storagectl SATA --port 2 --device 0 --type dvddrive --medium $seedIso
}

# ---------- Arranque del instalador ----------
VBox startvm soar-wazuh
VBox startvm soar-victima

# ---------- Kali ----------
# Quita de la lista las Kali antiguas (sus ficheros NO se borran)
foreach ($linea in (@(VBox list vms) -match "kali")) {
    if ($linea -match '\{(.+)\}') { VBox unregistervm $Matches[1] }
}

$destino = "$base\kali-soar"
New-Item -ItemType Directory -Force $destino | Out-Null
Write-Host "Descomprimiendo Kali (tarda unos minutos)..."
tar.exe -xf $z.FullName -C $destino
if ($LASTEXITCODE -ne 0) { throw "No se pudo descomprimir. Extrae el .7z a mano en $destino" }

$vbox = Get-ChildItem $destino -Recurse -Filter *.vbox | Select-Object -First 1
VBox registervm $vbox.FullName
$linea = @(VBox list vms) -match "kali" | Select-Object -First 1
if ($linea -notmatch '\{(.+)\}') { throw "No encuentro la Kali importada" }
$id = $Matches[1]
VBox modifyvm $id --name soar-kali
VBox modifyvm soar-kali --cpus 2 --memory 4096 --nic1 nat --nic2 intnet --intnet2 soarlab --nic3 none

Write-Host ""
Write-Host "Listo. En cada Ubuntu escribe 'yes' cuando pregunte 'Continue with autoinstall?'"
Write-Host "wazuh:   10.10.10.10  y  $red.10"
Write-Host "victima: 10.10.10.20  y  $red.20"
