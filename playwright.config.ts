import {defineConfig} from '@playwright/test'
export default defineConfig({
 testDir:'./tests/e2e',
 workers:1,
 use:{baseURL:'http://127.0.0.1:8877',channel:process.env.RN_BROWSER||'chrome',trace:'retain-on-failure'},
 webServer:{command:'uv run uvicorn research_navigator.main:app --app-dir services/api --port 8877',env:{RN_HOME:'.local/e2e-'+process.pid,RN_OFFLINE:'1',RN_ENABLE_OPENAI:'0'},url:'http://127.0.0.1:8877/api/health',reuseExistingServer:false}
})
