Add-Type -AssemblyName System.Drawing

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$refsDir = Join-Path $projectRoot "data\references\real-photos"
$outDir = Join-Path $projectRoot "outputs\final-cards\hypothesis-07"
$outPath = Join-Path $outDir "2026-06-03-h7-main-photo-real-composite.png"

$canvasWidth = 1024
$canvasHeight = 1536

function From-CodePoints {
    param([int[]]$Points)
    return (-join ($Points | ForEach-Object { [char]$_ }))
}

function Get-RefByLength {
    param(
        [string]$Directory,
        [long]$Length
    )

    $item = Get-ChildItem -Path $Directory -File | Where-Object { $_.Length -eq $Length } | Select-Object -First 1
    if (-not $item) {
        throw "Reference file with length $Length was not found in $Directory"
    }
    return $item
}

function New-RoundedRectPath {
    param(
        [float]$X,
        [float]$Y,
        [float]$Width,
        [float]$Height,
        [float]$Radius
    )

    $path = New-Object System.Drawing.Drawing2D.GraphicsPath
    $diameter = $Radius * 2
    $path.AddArc($X, $Y, $diameter, $diameter, 180, 90)
    $path.AddArc($X + $Width - $diameter, $Y, $diameter, $diameter, 270, 90)
    $path.AddArc($X + $Width - $diameter, $Y + $Height - $diameter, $diameter, $diameter, 0, 90)
    $path.AddArc($X, $Y + $Height - $diameter, $diameter, $diameter, 90, 90)
    $path.CloseFigure()
    return $path
}

function New-GradientBrush {
    param(
        [int]$Width,
        [int]$Height,
        [string]$TopHex,
        [string]$BottomHex
    )

    $rect = [System.Drawing.Rectangle]::new(0, 0, $Width, $Height)
    $top = [System.Drawing.ColorTranslator]::FromHtml($TopHex)
    $bottom = [System.Drawing.ColorTranslator]::FromHtml($BottomHex)
    return New-Object System.Drawing.Drawing2D.LinearGradientBrush($rect, $top, $bottom, 90)
}

function Get-CroppedBitmap {
    param(
        [System.Drawing.Bitmap]$Source,
        [int]$X,
        [int]$Y,
        [int]$Width,
        [int]$Height
    )

    $safeX = [Math]::Max(0, $X)
    $safeY = [Math]::Max(0, $Y)
    $safeWidth = [Math]::Min($Width, $Source.Width - $safeX)
    $safeHeight = [Math]::Min($Height, $Source.Height - $safeY)
    $rect = [System.Drawing.Rectangle]::new($safeX, $safeY, $safeWidth, $safeHeight)
    return $Source.Clone($rect, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
}

function Get-TrimmedBitmap {
    param(
        [System.Drawing.Bitmap]$Source,
        [int]$Threshold = 245
    )

    $minX = $Source.Width
    $minY = $Source.Height
    $maxX = -1
    $maxY = -1

    for ($y = 0; $y -lt $Source.Height; $y++) {
        for ($x = 0; $x -lt $Source.Width; $x++) {
            $pixel = $Source.GetPixel($x, $y)
            if ($pixel.A -eq 0) {
                continue
            }

            if ($pixel.R -lt $Threshold -or $pixel.G -lt $Threshold -or $pixel.B -lt $Threshold) {
                if ($x -lt $minX) { $minX = $x }
                if ($y -lt $minY) { $minY = $y }
                if ($x -gt $maxX) { $maxX = $x }
                if ($y -gt $maxY) { $maxY = $y }
            }
        }
    }

    if ($maxX -lt $minX -or $maxY -lt $minY) {
        return $Source.Clone([System.Drawing.Rectangle]::new(0, 0, $Source.Width, $Source.Height), [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    }

    $width = $maxX - $minX + 1
    $height = $maxY - $minY + 1
    return $Source.Clone([System.Drawing.Rectangle]::new($minX, $minY, $width, $height), [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
}

function Get-ScaledRect {
    param(
        [int]$SourceWidth,
        [int]$SourceHeight,
        [float]$TargetX,
        [float]$TargetY,
        [float]$TargetWidth,
        [float]$TargetHeight
    )

    $scale = [Math]::Min($TargetWidth / $SourceWidth, $TargetHeight / $SourceHeight)
    $drawWidth = $SourceWidth * $scale
    $drawHeight = $SourceHeight * $scale
    $drawX = $TargetX + (($TargetWidth - $drawWidth) / 2)
    $drawY = $TargetY + (($TargetHeight - $drawHeight) / 2)
    return [System.Drawing.RectangleF]::new($drawX, $drawY, $drawWidth, $drawHeight)
}

function Draw-FittedImage {
    param(
        [System.Drawing.Graphics]$Graphics,
        [System.Drawing.Image]$Image,
        [System.Drawing.RectangleF]$TargetRect
    )

    $dest = Get-ScaledRect `
        -SourceWidth $Image.Width `
        -SourceHeight $Image.Height `
        -TargetX $TargetRect.X `
        -TargetY $TargetRect.Y `
        -TargetWidth $TargetRect.Width `
        -TargetHeight $TargetRect.Height

    $Graphics.DrawImage($Image, $dest)
}

function Draw-CenteredText {
    param(
        [System.Drawing.Graphics]$Graphics,
        [string]$Text,
        [System.Drawing.Font]$Font,
        [System.Drawing.Brush]$Brush,
        [float]$X,
        [float]$Y,
        [float]$Width,
        [float]$Height
    )

    $format = New-Object System.Drawing.StringFormat
    $format.Alignment = [System.Drawing.StringAlignment]::Center
    $format.LineAlignment = [System.Drawing.StringAlignment]::Center
    $rect = [System.Drawing.RectangleF]::new($X, $Y, $Width, $Height)
    $Graphics.DrawString($Text, $Font, $Brush, $rect, $format)
    $format.Dispose()
}

function Draw-BadgeCircle {
    param(
        [System.Drawing.Graphics]$Graphics,
        [float]$X,
        [float]$Y,
        [float]$Size,
        [string]$TextTop,
        [string]$TextBottom
    )

    $yellow = [System.Drawing.ColorTranslator]::FromHtml("#FFD600")
    $navy = [System.Drawing.ColorTranslator]::FromHtml("#1A2B5E")
    $shadowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(45, 0, 0, 0))
    $fillBrush = New-Object System.Drawing.SolidBrush($yellow)
    $textBrush = New-Object System.Drawing.SolidBrush($navy)
    $shadowRect = [System.Drawing.RectangleF]::new(($X + 6), ($Y + 8), $Size, $Size)
    $circleRect = [System.Drawing.RectangleF]::new($X, $Y, $Size, $Size)

    $Graphics.FillEllipse($shadowBrush, $shadowRect)
    $Graphics.FillEllipse($fillBrush, $circleRect)

    $font1 = New-Object System.Drawing.Font("Segoe UI", 22, [System.Drawing.FontStyle]::Bold)
    $font2 = New-Object System.Drawing.Font("Segoe UI", 20, [System.Drawing.FontStyle]::Bold)
    Draw-CenteredText -Graphics $Graphics -Text $TextTop -Font $font1 -Brush $textBrush -X $X -Y ($Y + 22) -Width $Size -Height 40
    Draw-CenteredText -Graphics $Graphics -Text $TextBottom -Font $font2 -Brush $textBrush -X $X -Y ($Y + 54) -Width $Size -Height 40

    $font1.Dispose()
    $font2.Dispose()
    $shadowBrush.Dispose()
    $fillBrush.Dispose()
    $textBrush.Dispose()
}

function New-RotatedBitmap {
    param(
        [System.Drawing.Bitmap]$Source,
        [float]$Angle
    )

    $radians = [Math]::PI * $Angle / 180.0
    $sin = [Math]::Abs([Math]::Sin($radians))
    $cos = [Math]::Abs([Math]::Cos($radians))
    $newWidth = [int][Math]::Ceiling(($Source.Width * $cos) + ($Source.Height * $sin))
    $newHeight = [int][Math]::Ceiling(($Source.Width * $sin) + ($Source.Height * $cos))

    $bitmap = New-Object System.Drawing.Bitmap($newWidth, $newHeight)
    $bitmap.SetResolution($Source.HorizontalResolution, $Source.VerticalResolution)

    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
    $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
    $graphics.Clear([System.Drawing.Color]::Transparent)
    $graphics.TranslateTransform($newWidth / 2.0, $newHeight / 2.0)
    $graphics.RotateTransform($Angle)
    $graphics.TranslateTransform(-$Source.Width / 2.0, -$Source.Height / 2.0)
    $graphics.DrawImage($Source, 0, 0, $Source.Width, $Source.Height)
    $graphics.Dispose()

    return $bitmap
}

function Build-MainJarComposite {
    param(
        [string]$FinalJarPath
    )

    $finalJar = New-Object System.Drawing.Bitmap($FinalJarPath)
    $crop = Get-CroppedBitmap -Source $finalJar -X 130 -Y 30 -Width 1520 -Height 1760
    $finalJar.Dispose()
    return $crop
}

$titleText = From-CodePoints @(0x0420, 0x0423, 0x041C, 0x0411, 0x041E, 0x041A, 0x0421)
$subtitleText = From-CodePoints @(0x043D, 0x0430, 0x043A, 0x043B, 0x0435, 0x0439, 0x043A, 0x0438, 0x0020, 0x0434, 0x043B, 0x044F, 0x0020, 0x0442, 0x0432, 0x043E, 0x0440, 0x0447, 0x0435, 0x0441, 0x0442, 0x0432, 0x0430)
$badgeBottomText = From-CodePoints @(0x041D, 0x0410, 0x041A, 0x041B, 0x0415, 0x0415, 0x041A)
$giftBannerText = From-CodePoints @(0x041F, 0x0418, 0x041D, 0x0426, 0x0415, 0x0422, 0x0020, 0x0412, 0x0020, 0x041F, 0x041E, 0x0414, 0x0410, 0x0420, 0x041E, 0x041A)

$fairyFinal = Get-RefByLength -Directory $refsDir -Length 807785
$miniRefs = @(
    (Get-RefByLength -Directory $refsDir -Length 853908),
    (Get-RefByLength -Directory $refsDir -Length 1264599),
    (Get-RefByLength -Directory $refsDir -Length 13471919),
    (Get-RefByLength -Directory $refsDir -Length 241328),
    (Get-RefByLength -Directory $refsDir -Length 1142117),
    (Get-RefByLength -Directory $refsDir -Length 787657),
    (Get-RefByLength -Directory $refsDir -Length 1547875)
)

New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$canvas = New-Object System.Drawing.Bitmap($canvasWidth, $canvasHeight)
$graphics = [System.Drawing.Graphics]::FromImage($canvas)
$graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
$graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

$bgBrush = New-GradientBrush -Width $canvasWidth -Height $canvasHeight -TopHex "#E8F4FF" -BottomHex "#F0F8FF"
$graphics.FillRectangle($bgBrush, 0, 0, $canvasWidth, $canvasHeight)
$bgBrush.Dispose()

$navy = [System.Drawing.ColorTranslator]::FromHtml("#1A2B5E")
$pink = [System.Drawing.ColorTranslator]::FromHtml("#FF6B9D")
$darkPlaque = [System.Drawing.ColorTranslator]::FromHtml("#222222")
$shadowBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(35, 0, 0, 0))
$whiteBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
$navyBrush = New-Object System.Drawing.SolidBrush($navy)
$pinkBrush = New-Object System.Drawing.SolidBrush($pink)
$darkBrush = New-Object System.Drawing.SolidBrush($darkPlaque)

$titleFont = New-Object System.Drawing.Font("Segoe UI", 38, [System.Drawing.FontStyle]::Bold)
$subtitleFont = New-Object System.Drawing.Font("Segoe UI", 17, [System.Drawing.FontStyle]::Regular)
$giftFont = New-Object System.Drawing.Font("Segoe UI", 24, [System.Drawing.FontStyle]::Bold)
$miniPlaqueFont = New-Object System.Drawing.Font("Segoe UI", 16, [System.Drawing.FontStyle]::Bold)
$noteFont = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Regular)
$noteBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(150, 26, 43, 94))

Draw-CenteredText -Graphics $graphics -Text $titleText -Font $titleFont -Brush $navyBrush -X 220 -Y 36 -Width 584 -Height 48
Draw-CenteredText -Graphics $graphics -Text $subtitleText -Font $subtitleFont -Brush $navyBrush -X 220 -Y 82 -Width 584 -Height 26
Draw-BadgeCircle -Graphics $graphics -X 36 -Y 34 -Size 126 -TextTop "750" -TextBottom $badgeBottomText

$plaquePath = New-RoundedRectPath -X 850 -Y 48 -Width 126 -Height 48 -Radius 12
$plaqueShadowPath = New-RoundedRectPath -X 854 -Y 52 -Width 126 -Height 48 -Radius 12
$graphics.FillPath($shadowBrush, $plaqueShadowPath)
$graphics.FillPath($darkBrush, $plaquePath)
Draw-CenteredText -Graphics $graphics -Text "TikTok" -Font $miniPlaqueFont -Brush $whiteBrush -X 850 -Y 48 -Width 126 -Height 48
$plaquePath.Dispose()
$plaqueShadowPath.Dispose()

$mainJar = Build-MainJarComposite -FinalJarPath $fairyFinal.FullName
$rotatedJar = New-RotatedBitmap -Source $mainJar -Angle 10
$jarDest = Get-ScaledRect -SourceWidth $rotatedJar.Width -SourceHeight $rotatedJar.Height -TargetX 170 -TargetY 150 -TargetWidth 680 -TargetHeight 910
$graphics.DrawImage($rotatedJar, $jarDest)

$panelWidth = 128
$panelHeight = 102
$panelGap = 10
$rowWidth = ($panelWidth * $miniRefs.Count) + ($panelGap * ($miniRefs.Count - 1))
$rowX = ($canvasWidth - $rowWidth) / 2
$rowY = 1128

for ($i = 0; $i -lt $miniRefs.Count; $i++) {
    $panelX = $rowX + ($i * ($panelWidth + $panelGap))
    $panelShadow = New-RoundedRectPath -X ($panelX + 4) -Y ($rowY + 6) -Width $panelWidth -Height $panelHeight -Radius 18
    $panelPath = New-RoundedRectPath -X $panelX -Y $rowY -Width $panelWidth -Height $panelHeight -Radius 18
    $graphics.FillPath($shadowBrush, $panelShadow)
    $graphics.FillPath($whiteBrush, $panelPath)

    $sourceImage = New-Object System.Drawing.Bitmap($miniRefs[$i].FullName)
    $image = Get-TrimmedBitmap -Source $sourceImage
    $innerRect = [System.Drawing.RectangleF]::new(($panelX + 6), ($rowY + 6), ($panelWidth - 12), ($panelHeight - 12))
    $graphics.SetClip($panelPath)
    Draw-FittedImage -Graphics $graphics -Image $image -TargetRect $innerRect
    $graphics.ResetClip()

    $sourceImage.Dispose()
    $image.Dispose()
    $panelShadow.Dispose()
    $panelPath.Dispose()
}

$giftShadow = New-RoundedRectPath -X 106 -Y 1268 -Width 812 -Height 74 -Radius 22
$giftPath = New-RoundedRectPath -X 100 -Y 1260 -Width 812 -Height 74 -Radius 22
$graphics.FillPath($shadowBrush, $giftShadow)
$graphics.FillPath($pinkBrush, $giftPath)
Draw-CenteredText -Graphics $graphics -Text $giftBannerText -Font $giftFont -Brush $whiteBrush -X 100 -Y 1260 -Width 812 -Height 74
$giftShadow.Dispose()
$giftPath.Dispose()

Draw-CenteredText -Graphics $graphics -Text "Real-photo composite from project references" -Font $noteFont -Brush $noteBrush -X 120 -Y 1360 -Width 784 -Height 26

$canvas.Save($outPath, [System.Drawing.Imaging.ImageFormat]::Png)

$noteBrush.Dispose()
$noteFont.Dispose()
$giftFont.Dispose()
$miniPlaqueFont.Dispose()
$subtitleFont.Dispose()
$titleFont.Dispose()
$shadowBrush.Dispose()
$whiteBrush.Dispose()
$navyBrush.Dispose()
$pinkBrush.Dispose()
$darkBrush.Dispose()
$mainJar.Dispose()
$rotatedJar.Dispose()
$graphics.Dispose()
$canvas.Dispose()

Write-Output "Saved: $outPath"
