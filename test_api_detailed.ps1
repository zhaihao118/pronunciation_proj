$ErrorActionPreference = "Stop"

Write-Host "=== 测试发音分析API ===" -ForegroundColor Green
Write-Host ""

try {
    Write-Host "测试单词: hello" -ForegroundColor Yellow
    $response = Invoke-RestMethod -Uri 'http://127.0.0.1:5000/pronounce/hello' -Method GET
    
    Write-Host "API响应:" -ForegroundColor Cyan
    $response | ConvertTo-Json -Depth 3 | Write-Host
    
    Write-Host ""
    Write-Host "=== 解析结果 ===" -ForegroundColor Green
    Write-Host "单词: $($response.word)"
    Write-Host "ARPAbet: $($response.arpabet)"
    Write-Host "IPA: $($response.ipa)"
    Write-Host "音节数: $($response.syllable_count)"
    Write-Host "有音频: $($response.audio -ne $null)"
    Write-Host "有音素音频: $($response.phoneme_audio -ne $null)"
    
    if ($response.silent_letters -and $response.silent_letters.Count -gt 0) {
        Write-Host "静音字母: $($response.silent_letters.Count) 个"
    } else {
        Write-Host "静音字母: 无"
    }
    
    Write-Host ""
    Write-Host "测试成功！" -ForegroundColor Green
    
} catch {
    Write-Host "测试失败: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "请确保Flask应用正在运行在 http://127.0.0.1:5000" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "按任意键退出..."
Read-Host