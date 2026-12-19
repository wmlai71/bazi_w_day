# 八字旺財日

Streamlit 公開 app 版。用戶先到排盤網站查詢八字，再按照結果輸入四柱八個字、身強弱、喜用／忌神和現行大運（可不輸入），計算未來 30 日旺財日 Top 5。

## 部署

1. 在 GitHub 開新 repository（例如 `BAZI_W_DAY`）。
2. 上傳 `app.py`、`bazi_core.py`、`requirements.txt` 三個檔案到 repository 根目錄。
3. 到 share.streamlit.io 用 GitHub 登入，按 Create app。
4. 選 repository、branch `main`、main file `app.py`，按 Deploy。

回測記錄只保存在用戶目前瀏覽階段，可下載 CSV 保存；不會上傳到伺服器。
