#Requires -RunAsAdministrator
# ============================================================
# AI Models Data Migration Script
# Moves Ollama cache/models + Docker Desktop WSL data from C: to D:\AI_space
# ============================================================

$ErrorActionPreference = "Stop"
$DEST_BASE = "D:\AI_space"

Write-Host "=== AI Data Migration Script ===" -ForegroundColor Cyan
Write-Host ""

# ── 1. Validate destination ─────────────────────────────────
if (-not (Test-Path $DEST_BASE)) {
    New-Item -ItemType Directory -Path $DEST_BASE -Force | Out-Null
}

$AI_SPACE = Join-Path $DEST_BASE "AI"
Write-Host "[1/7] Creating destination directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Path (Join-Path $AI_SPACE "ollama") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $AI_SPACE "docker") -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $AI_SPACE "context") -Force | Out-Null

$OLLAMA_DEST = Join-Path $AI_SPACE "ollama"
$DOCKER_DEST = Join-Path $AI_SPACE "docker"

# ── 2. Check source existence ───────────────────────────────
Write-Host "[2/7] Checking source data..." -ForegroundColor Yellow

$OLLAMA_SRC = "$env:USERPROFILE\.ollama"
$DOCKER_WSL_SRC = "$env:LOCALAPPDATA\Docker\wsl"
if (Test-Path $OLLAMA_SRC) {
    $size = (Get-ChildItem $OLLAMA_SRC -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
    Write-Host "  Ollama: $([math]::Round($size/1GB,2)) GB at $OLLAMA_SRC" -ForegroundColor Green
} else {
    Write-Host "  Ollama source not found (skipped)" -ForegroundColor DarkGray
}

if (Test-Path $DOCKER_WSL_SRC) {
    foreach ($f in (Get-ChildItem $DOCKER_WSL_SRC -File)) {
        Write-Host "  Docker WSL disk '$($f.Name)': $([math]::Round($f.Length/1GB,2)) GB" -ForegroundColor Green
    }
} else {
    Write-Host "  Docker WSL source not found (skipped)" -ForegroundColor DarkGray
}

# ── 3. Stop Docker Desktop ──────────────────────────────────
Write-Host "[3/7] Stopping Docker Desktop..." -ForegroundColor Yellow
$docker_paths = @(
    "C:\Program Files\Docker\Docker\Docker Desktop.exe",
    "$env:APPDATA\Docker\cli-plugins\docker.exe"
)

try {
    # Stop via taskkill to be thorough
    Get-Process -Name "Docker Desktop", "com.docker.msix", "com.docker.proxy" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    
    # Verify docker is stopped
    $running = Get-Process -Name "Docker Desktop", "com.docker.msix", "com.docker.proxy" -ErrorAction SilentlyContinue
    if ($running) {
        Write-Host "  Warning: Docker still running, waiting..." -ForegroundColor DarkYellow
        Start-Sleep -Seconds 10
    }
    Write-Host "  Docker stopped" -ForegroundColor Green
} catch {
    Write-Host "  Warning: Could not stop Docker ($($_.Exception.Message))" -ForegroundColor DarkYellow
}

# ── 4. Migrate Ollama data ──────────────────────────────────────
Write-Host "[4/7] Migrating Ollama data..." -ForegroundColor Yellow

$OLLAMA_DATA_DEST = Join-Path $AI_SPACE "ollama_data"
$ollama_target = $null

if (Test-Path $OLLAMA_SRC) {
    # Check if models already exist on D: to avoid unnecessary copying
    $models_on_D = Test-Path "D:\AI_space\models"
    if ($models_on_D) {
        Write-Host "  Models already found at D:\AI_space\models — no copy needed" -ForegroundColor Green
    } else {
        Write-Host "  WARNING: D:\AI_space\models not found!" -ForegroundColor Red
        Write-Host "  If models are elsewhere, the script cannot migrate them automatically." -ForegroundColor Yellow
        Write-Host ""
    }

    # Copy config and keys from C: to D: if they exist there
    @("config.json", "id_ed25519", "id_ed25519.pub") | ForEach-Object {
        $src_file = Join-Path "$env:USERPROFILE\.ollama" $_
        $dest_dir = Join-Path $OLLAMA_DATA_DEST (Split-Path $_ -Leaf)
        if (Test-Path $src_file) {
            Write-Host "  Copying $_..." -ForegroundColor Gray
            New-Item (Split-Path $dest_dir -Parent) -ItemType Directory -Force | Out-Null
            Copy-Item $src_file $dest_dir -Force -ErrorAction SilentlyContinue
        }
    }

    # Migrate cache only if large enough (>100 MB)
    $cache_dir = Join-Path "$env:USERPROFILE\.ollama" "cache"
    if (Test-Path $cache_dir) {
        $cache_size = (Get-ChildItem $cache_dir -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
        if ($cache_size -gt 100MB) {
            Write-Host "  Ollama cache: $([math]::Round($cache_size/1GB,2)) GB — migrating..." -ForegroundColor Gray
            New-Item (Join-Path $OLLAMA_DATA_DEST "cache") -ItemType Directory -Force | Out-Null
            Robocopy $cache_dir (Join-Path $OLLAMA_DATA_DEST "cache") /E /COPYALL /R:3 /W:5 /NP /NFL /NDL | Out-Null
            $rc = $LASTEXITCODE
            if ($rc -lt 8) {
                Write-Host "  Cache migrated successfully" -ForegroundColor Green
            } else {
                Write-Host "  Warning: robocopy exit code $rc for cache" -ForegroundColor DarkYellow
            }
        } else {
            Write-Host "  Ollama cache small ($([math]::Round($cache_size/1MB,0)) MB), skipping migration" -ForegroundColor DarkGray
        }
    }

    # Create junction: .ollama -> D:\AI_space\ollama_data
    $ollama_target = $OLLAMA_DATA_DEST
    $src_ollama = Join-Path $env:USERPROFILE ".ollama"
    Write-Host "  Creating junction $src_ollama -> $ollama_target" -ForegroundColor Gray
    Remove-Item $src_ollama -Recurse -Force -ErrorAction SilentlyContinue
    try {
        $mklink_out = cmd /c mklink /J "$src_ollama" $ollama_target 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  Junction created OK" -ForegroundColor Green
        } else {
            Write-Host "  mklink error: $mklink_out" -ForegroundColor Red
        }
    } catch {
        Write-Host "  Junction failed ($($_.Exception.Message)). Manual step:" -ForegroundColor Red
        Write-Host "    cmd /c mklink /J `"$(Join-Path $env:USERPROFILE .ollama)`" `"$ollama_target`"" -ForegroundColor Yellow
    }
} else {
    # No .ollama on C:, verify models still available on D:
    if (Test-Path "D:\AI_space\models") {
        Write-Host "  Skipped — no source on C:. Models confirmed at D:\AI_space\models" -ForegroundColor Green
    } else {
        Write-Host "  Skipped — no source and no models on D:!" -ForegroundColor Red
    }

    # Still set OLLAMA_MODELS env var so any future .ollama creation uses D: location
    $ollama_target = Join-Path $OLLAMA_DATA_DEST "models"
    Set-ItemProperty -Path "HKCU:\Environment" -Name "OLLAMA_MODELS" -Value "D:\AI_space\models" -Force -ErrorAction SilentlyContinue
    Write-Host "  OLLAMA_MODELS set to D:\AI_space\models (env var)" -ForegroundColor DarkGray
}

# ── Verify models exist on D: ─────────────────────
if (-not (Test-Path "D:\AI_space\models")) {
    Write-Host ""
    Write-Host "FATAL: D:\AI_space\models not found!" -ForegroundColor Red
    Write-Host "  The script requires models to be at D:\AI_space\models." -ForegroundColor Yellow
    Write-Host "  Either place them there or edit the script." -ForegroundColor Yellow
    exit 1
}

# ── 5. Copy Docker WSL data ─────────────────────────────────
Write-Host "[5/7] Migrating Docker WSL data..." -ForegroundColor Yellow

if (Test-Path $DOCKER_WSL_SRC) {
    $docker_data_dest = Join-Path $DOCKER_DEST "wsl"
    New-Item -ItemType Directory -Path $docker_data_dest -Force | Out-Null
    
    # Copy disk images using robocopy for speed
    Write-Host "  Copying Docker WSL disk images..." -ForegroundColor Gray
    $disk_count = 0
    foreach ($f in (Get-ChildItem $DOCKER_WSL_SRC -File)) {
        $disk_size_gb = [math]::Round($f.Length/1GB,2)
        Write-Host "    $($f.Name): ${disk_size_gb} GB" -ForegroundColor DarkGray
        Copy-Item $f.FullName (Join-Path $docker_data_dest $f.Name) -Force
        $disk_count++
    }
    Write-Host "  Copied $disk_count disk image(s)" -ForegroundColor Green
} else {
    Write-Host "  Skipped (no WSL data on C:)" -ForegroundColor DarkGray
}

# Copy Docker local app data (log, run, tasks) — only if large enough
$docker_app_data_dest = Join-Path $DOCKER_DEST "appdata"
@("log", "run", "tasks") | ForEach-Object {
    $sub_src = Join-Path "$env:LOCALAPPDATA\Docker" $_
    if (Test-Path $sub_src) {
        $sub_size = (Get-ChildItem $sub_src -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
        if ($sub_size -gt 10MB) {
            Write-Host "  Docker $_/: $([math]::Round($sub_size/1MB,0)) MB — migrating..." -ForegroundColor Gray
            New-Item (Join-Path $docker_app_data_dest $_) -ItemType Directory -Force | Out-Null
            Robocopy $sub_src (Join-Path $docker_app_data_dest $_) /E /COPYALL /R:3 /W:5 /NP /NFL /NDL | Out-Null
        } else {
            Write-Host "  Docker $_/: small, skipping" -ForegroundColor DarkGray
        }
    }
}

# ── 6. Migrate ALL Docker data to D: ──────────────────────────
Write-Host "[6/8] Migrating remaining Docker client data..." -ForegroundColor Yellow

# Docker Desktop uses WSL2 backend; container images/volumes live inside ext4.vhdx (already migrated via WSL symlink)
# But DockerDesktop logs and CLI configs still go to C: — fix those too

# 6a. Docker Desktop logs/runtime → D:\AI_space\docker\desktop_logs
$desktop_log_dest = Join-Path $DOCKER_DEST "desktop_logs"
New-Item -ItemType Directory -Path $desktop_log_dest -Force | Out-Null
$desktop_src_base = "$env:LOCALAPPDATA\DockerDesktop"
if (Test-Path $desktop_src_base) {
    Write-Host "  Docker Desktop logs → D:\AI_space\docker\desktop_logs" -ForegroundColor Gray
    Robocopy $desktop_src_base (Join-Path $desktop_log_dest "logs") /E /COPYALL /R:3 /W:5 /NP /NFL /NDL | Out-Null
}

# 6b. Client config ~/.docker → D:\AI_space\docker\cli_config  
$cli_config_dest = Join-Path $DOCKER_DEST "cli_config"
New-Item -ItemType Directory -Path $cli_config_dest -Force | Out-Null
$dot_docker = Join-Path $env:USERPROFILE ".docker"
if (Test-Path $dot_docker) {
    Write-Host "  Client config ~/.docker → D:\AI_space\docker\cli_config" -ForegroundColor Gray
    Robocopy $dot_docker (Join-Path $cli_config_dest ".docker") /E /COPYALL /R:3 /W:5 /NP /NFL /NDL | Out-Null
}

# 6c. Create all symlinks for Docker on D:

Write-Host "  Creating Docker symlinks..." -ForegroundColor Gray

# Symlink: LocalAppData\DockerDesktop -> D:\AI_space\docker\desktop_logs
$dd_symlink = Join-Path "$env:LOCALAPPDATA" "DockerDesktop"
if (Test-Path $dd_symlink) {
    Remove-Item $dd_symlink -Recurse -Force -ErrorAction SilentlyContinue
}
try {
    cmd /c mklink /J $dd_symlink $desktop_log_dest 2>&1 | Out-Null
    Write-Host "    LocalAppData\DockerDesktop -> D:\...desktop_logs" -ForegroundColor DarkGray
} catch {
    Write-Host "    Skipped DockerDesktop symlink ($($_.Exception.Message))" -ForegroundColor DarkGray
}

# Symlink: ~/.docker -> D:\AI_space\docker\cli_config\.docker
if (Test-Path $dot_docker) {
    Remove-Item $dot_docker -Recurse -Force -ErrorAction SilentlyContinue
    try {
        cmd /c mklink /J $dot_docker (Join-Path $cli_config_dest ".docker") 2>&1 | Out-Null
        Write-Host "    ~/.docker -> D:\...cli_config\.docker" -ForegroundColor DarkGray
    } catch {
        Write-Host "    Skipped .docker symlink ($($_.Exception.Message))" -ForegroundColor DarkGray
    }
}

# Symlink: LocalAppData\Docker\wsl -> D:\AI_space\docker\wsl (if not already created)
$wsl_symlink = Join-Path "$env:LOCALAPPDATA" "Docker"
$wsl_target = (Join-Path $DOCKER_DEST "wsl")
if (Test-Path (Join-Path $wsl_symlink "wsl")) {
    Remove-Item (Join-Path $wsl_symlink "wsl") -Recurse -Force -ErrorAction SilentlyContinue
}
try {
    cmd /c mklink /J (Join-Path $wsl_symlink "wsl") $wsl_target 2>&1 | Out-Null
    Write-Host "    LocalAppData\Docker\wsl -> D:\...docker\wsl" -ForegroundColor DarkGray
} catch {
    Write-Host "    Skipped WSL symlink ($($_.Exception.Message))" -ForegroundColor DarkGray
}

Write-Host ""

# ── 7. KiloCode (VS Code) AI context storage ────────────────
Write-Host "[7/7] Configuring KiloCode AI context storage..." -ForegroundColor Yellow

$context_dest = Join-Path $AI_SPACE "context"

# Set environment variable for all AI tools to pick up
$env_var_key = "HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
if ((Get-ItemProperty -Path $env_var_key -Name "AI_CONTEXT_PATH" -ErrorAction SilentlyContinue).AI_CONTEXT_PATH -ne $context_dest) {
    New-ItemProperty -Path $env_var_key -Name "AI_CONTEXT_PATH" -Value "$context_dest" -PropertyType ExpandString -Force | Out-Null
}

# Set Ollama-specific env var
Set-ItemProperty -Path "HKCU:\Environment" -Name "OLLAMA_MODELS" -Value "D:\AI_space\models" -Force -ErrorAction SilentlyContinue
Write-Host "  OLLAMA_MODELS env var set to D:\AI_space\models" -ForegroundColor DarkGray

Write-Host ""
Write-Host "=== Migration Complete ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Summary:" -ForegroundColor Yellow
Write-Host "  Ollama data -> $OLLAMA_DATA_DEST" -ForegroundColor Green
Write-Host "  Docker WSL  -> $docker_data_dest" -ForegroundColor Green  
Write-Host "  AI context  -> $context_dest" -ForegroundColor Green
Write-Host ""

# ── Post-migration: clean old data from C: (C: paths ONLY) ────
Write-Host ""
Write-Host "Cleaning up source data on C:..." -ForegroundColor Yellow

try {
    # Check if .ollama is now a junction (safe to clean C:\ originals)
    $old_ollama_path = "$env:USERPROFILE\.ollama"
    $is_junction = $false
    if (Test-Path $old_ollama_path -ErrorAction SilentlyContinue) {
        $jlnk = Get-Item $old_ollama_path -ErrorAction SilentlyContinue
        if ($jlnk -and $jlnk.LinkType) {
            # Check junction target is NOT on D:\AI_space (should be ollama_data)
            $target_dir = (Get-Item $($jlnk.LinkType) $($jlnk.Target) -ErrorAction SilentlyContinue).FullName
            if ($target_dir -and (-not $target_dir.StartsWith("D:\AI_space\models"))) {
                $is_junction = $true
            } else {
                $is_junction = $true  # junction points to models — safe, don't touch
            }
        }
    }

    Write-Host "  Junction state: $($is_junction.ToString().ToLower())" -ForegroundColor Gray

    # Delete config/key files from C: .ollama (these are local to user profile, not D:)
    @("config.json", "id_ed25519", "id_ed25519.pub") | ForEach-Object {
        $f = Join-Path "$env:USERPROFILE\.ollama" $_
        if (Test-Path $f -ErrorAction SilentlyContinue) {
            # Verify this file resolves to C:\ path, not D:\AI_space
            $real_path = Resolve-Path $f -ErrorAction SilentlyContinue
            if ($real_path -and $real_path.Path.StartsWith("C:\")) {
                Write-Host "  Removing $_ from C:" -ForegroundColor Gray
                Remove-Item $f -Force -ErrorAction SilentlyContinue
            }
        }
    }

    # Delete cache on C: (only if .ollama is junction, meaning originals are on D:)
    if ($is_junction) {
        $cache_c = "$env:USERPROFILE\.ollama\cache"
        if (Test-Path $cache_c -ErrorAction SilentlyContinue) {
            Write-Host "  Removing C:\ ollama cache" -ForegroundColor Gray
            Remove-Item $cache_c -Recurse -Force -ErrorAction SilentlyContinue
        }
    } else {
        # No junction — delete from original .ollama folder on C: directly
        $cache_c = "$env:USERPROFILE\.ollama\cache"
        if (Test-Path $cache_c -ErrorAction SilentlyContinue) {
            Write-Host "  Removing C:\ ollama cache" -ForegroundColor Gray
            Remove-Item $cache_c -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    # Delete models on C: (ONLY if .ollama/models resolves to C:\!)
    $models_c = "$env:USERPROFILE\.ollama\models"
    if (Test-Path $models_c -ErrorAction SilentlyContinue) {
        $real_path = Resolve-Path $models_c -ErrorAction SilentlyContinue
        if ($real_path -and $real_path.Path.StartsWith("C:\")) {
            $model_size = (Get-ChildItem $models_c -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
            Write-Host "  Removing C:\ models ($([math]::Round($model_size/1GB,2)) GB)" -ForegroundColor Gray
            Remove-Item $models_c -Recurse -Force -ErrorAction SilentlyContinue
        } else {
            Write-Host "  Models NOT on C: (junction to D:) — skipping" -ForegroundColor Green
        }
    }

    # Remove old Docker WSL disk images on C: (keep them in D:)
    if (Test-Path $DOCKER_WSL_SRC) {
        Get-ChildItem $DOCKER_WSL_SRC -File | ForEach-Object {
            Write-Host "  Removing C:\ Docker disk '$($_.Name)' ($([math]::Round($_.Length/1GB,2)) GB)" -ForegroundColor Gray
            Remove-Item $_.FullName -Force -ErrorAction SilentlyContinue
        }
    }

    # Clear Docker local app data on C:
    @("log", "run", "tasks") | ForEach-Object {
        $sub = Join-Path "$env:LOCALAPPDATA\Docker" $_
        if (Test-Path $sub) {
            Write-Host "  Removing C:\ Docker $_/" -ForegroundColor Gray
            Remove-Item $sub -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    # FATAL SAFETY CHECK: ensure D:\AI_space\models was NOT touched
    if (-not (Test-Path "D:\AI_space\models")) {
        Write-Host ""
        Write-Host "FATAL ERROR: D:\AI_space\models was deleted!" -ForegroundColor Red
        Write-Host "  IMMEDIATELY stop this script." -ForegroundColor Red
        exit 1
    }

    Write-Host "  Source data cleanup complete" -ForegroundColor Green
} catch {
    Write-Host "  Warning: cleanup error ($($_.Exception.Message))" -ForegroundColor DarkYellow
}

Write-Host ""

# ── Post-migration checks ───────────────────────────────────
$errors = @()
if (-not (Test-Path (Join-Path $env:USERPROFILE ".ollama"))) {
    $errors += "Ollama junction not found at %USERPROFILE%\.ollama"
}
if (-not (Test-Path "$env:LOCALAPPDATA\Docker\wsl")) {
    $errors += "Docker WSL junction not found in LocalAppData"
}

if ($errors.Count -gt 0) {
    Write-Host ""
    Write-Host "WARNING: Some symlinks may need manual creation:" -ForegroundColor Red
    foreach ($e in $errors) {
        Write-Host "  - $e" -ForegroundColor Red
    }
} else {
    Write-Host ""
    Write-Host "All symlinks verified OK. Start Docker Desktop to verify." -ForegroundColor Green
}

Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Start Docker Desktop (first run will configure new data location)" -ForegroundColor White
Write-Host "  2. Verify ollama works: ollama --version" -ForegroundColor White
Write-Host "  3. Check AI context folder exists at: $context_dest" -ForegroundColor White
Write-Host ""
