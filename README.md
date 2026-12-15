# 楠梓園區匝道工程物價指數監測系統 V1.0.1 Netlify 部署候選版

## 設定
- 正式契約基準月：民國115年1月（2026-01），可切換並儲存在該瀏覽器；可按「恢復正式基準月」。本版另用新的基準月記憶鍵，避免舊版114年12月的設定沿用。
- 門檻：±2.5%，原始精度比較、顯示四位小數；正式進位規則待確認。
- 28種指數、5,564筆初始歷史資料至115年11月；全部共同完整期間102/01–115/11。
- 附表二外固定排除五類；完整金屬製品先判斷，再依已啟動鋼筋、鋼板排除後指數計算；推導情境及剩餘比例疑義須經機關確認。
- 暫不啟用通知（不需郵件密碼或收件人）。網站公開狀態由管理員設定，機關使用須先取得資安核准。

## 正式部署（推薦：GitHub + Netlify）
1. 解壓縮完整 ZIP。開啟 https://github.com/new ，建立空白私人 repository（例如 nazih-cci）。不要先建立 README。上傳解壓縮後的所有檔案及目錄至 main 分支；確認 `.github/workflows/update.yml` 在 repository 內，不能遺漏隱藏目錄。可用 GitHub Desktop 或 Git 命令上傳。不要上傳 HAR、測試原始帳號資料或任何機密文件。本套件內的測試資料僅為官方公開回傳內容。
2. 到 https://app.netlify.com/ ，Add new project > Import a Git repository > GitHub，完成授權，選擇剛建立的 repository。Production branch = main，Base directory 留空，Build command 留空，Publish directory = public（已在 netlify.toml 設定）。確認 Publish/Deploy。
3. 網站完成後打開 Netlify 分配的網址，確認基準月115年1月、最新月份115年11月、28/28種類、5,564筆。這些是初始資料，不代表雲端已更新。
4. GitHub repository 的 Actions > CCI daily official update > Run workflow（選 main）。如果 Actions 被停用，須依機關政策由管理員核准開啟。工作流程僅需要 repository contents: write；如果組織政策或分支保護阻擋，請由管理員處理，勿自行繞過。執行成功後會保存 public/data.json，Netlify 應收到 Git 更新並自動部署。若沒有自動部署，檢查 Netlify 的 Continuous deployment、GitHub App 權限與 Deploy log。
5. 回到網址，按「重新讀取網站資料」，確認最近檢查時間、官方CCI 19組與完整總指數Excel均成功、最新月份28/28，以及 Excel 可開啟、列印 PDF 正常。務必比對正式物調基準及官方資料。網站按鈕只是重新載入已發布資料，不會觸發上游擷取；手動擷取由 GitHub Actions 執行。

### 以 Git 命令上傳（已安裝 Git 時，於解壓縮根目錄操作）
```
git init -b main
git add .
git commit -m "Initial CCI Netlify deployment"
git remote add origin https://github.com/你的帳號/nazih-cci.git
git push -u origin main
```
如需要登入，使用 GitHub 官方授權方式；不須把 token 或密碼提供給 ChatGPT。

### 只想先看網站
可直接用 Chrome 開啟 public/index.html（內建快照），或將 public 資料夾拖曳至 https://app.netlify.com/drop 。只拖曳 public **沒有每日自動更新**；正式模式必須連結含工作流程的 GitHub repository。

## 雲端每日更新
- `.github/workflows/update.yml` 每日 UTC 01:00（臺灣09:00）預定執行；GitHub 排程可能延遲。亦支援 Run workflow。
- `refresh.py` 使用現有官方19組公開查詢及完整總指數工作簿。每次查詢可等待60秒、暫時性失敗最多3次；全部成功且月份/基期/數列完整才發佈。查詢上限為前一月，容許官方尚未公布新月；若兩來源不同步則保留舊資料並記錄錯誤。遇官方換基停下等待人工確認。特殊指數回應無明示基期，仍用110年平均約100檢核，非官方明示基期。
- 更新時保留既有資料，新增及每次修正值寫入 `history`，`revisions` 顯示首次與最新差異。`last_checked` 是執行檢查時間，不是官方發布日期。每次檢查（含失敗狀態）寫入資料檔，觸發 Netlify 發布。Git 歷史另可追溯變更。
- `public` 為唯一發佈目錄；其他程式和測試檔不會公開於網站。私人 GitHub repository 不等於私人 Netlify 網站；請另行確認網站訪問控制。若不希望對外公開，需使用機關核准的存取保護方案。
- 本版不使用 Netlify Functions、常駐 Python 或 SQLite；Excel 在瀏覽器端生成真正 .xlsx，PDF 用瀏覽器列印。自動更新及部署均需服務帳號及可用額度，請查兩平台方案；不可保證免費或永遠準時。GitHub 公開 repository 無活動60天排程可能停用，建議使用私人 repository 並監控 Actions 執行情形。

## 測試及驗收
本機執行 `python -m unittest test_release test_cloud test_settings`（不發送網路請求），包括全部19組真實回應重播、資料庫一致性、修正保留、缺漏及倒退拒絕。瀏覽器腳本語法檢查及 XLSX 讀回測試已完成。正式 Netlify/GitHub 實際部署與官方網路請求尚未在雲端驗證，不能宣稱已上線。

## V1.0.1 修改紀錄
僅更新正式基準月、恢復按鈕、版本顯示及說明；資料及排程沿用 V1.0。未正式上線、未執行雲端即時查詢。
