import React from 'react';
import ReactDOM from 'react-dom/client';
import { ConfigProvider } from 'antd';
import 'antd/dist/reset.css';
import App from './App';
import './styles.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider
      theme={{
        token: {
          colorPrimary: '#FF6B4A',
          colorInfo: '#FF6B4A',
          colorLink: '#E4522F',
          colorText: '#2B2422',
          colorTextSecondary: '#7A6B64',
          colorBgLayout: '#FBF8F3',
          colorBorder: '#EFE3DA',
          borderRadius: 12,
          borderRadiusLG: 18,
          fontFamily: 'MiSans, "HarmonyOS Sans SC", "PingFang SC", "Microsoft YaHei", system-ui, sans-serif',
        },
        components: {
          Button: { fontWeight: 600, primaryShadow: '0 8px 20px rgba(255, 107, 74, 0.22)' },
          Segmented: { itemSelectedBg: '#FFFFFF', trackBg: '#F4EBE4', borderRadius: 14 },
          Modal: { borderRadiusLG: 22 },
          Input: { activeBorderColor: '#FF8F72', hoverBorderColor: '#FFA990' },
          Steps: { colorPrimary: '#FF6B4A' },
        },
      }}
    >
      <App />
    </ConfigProvider>
  </React.StrictMode>,
);
