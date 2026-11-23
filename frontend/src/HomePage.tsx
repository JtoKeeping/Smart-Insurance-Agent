import {
  CustomerServiceOutlined,
  LoginOutlined,
} from '@ant-design/icons';
import { Alert, Button, Empty, Modal, Segmented, Skeleton } from 'antd';
import { useEffect, useState } from 'react';

import { listProducts } from './api';
import { AuthModal } from './AuthModal';
import { Brand } from './Brand';
import { CATEGORY_LABELS } from './categoryLabels';
import { ProductCard } from './ProductCard';
import type { AuthSession, InsuranceCategory, Product } from './types';

type CategoryFilter = InsuranceCategory | 'all';

const CATEGORY_OPTIONS: Array<{ label: string; value: CategoryFilter }> = [
  { label: '全部', value: 'all' },
  { label: '医疗险', value: 'medical' },
  { label: '重疾险', value: 'critical_illness' },
  { label: '寿险', value: 'life' },
  { label: '意外险', value: 'accident' },
];

interface HomePageProps {
  session: AuthSession | null;
  initialAuthOpen?: boolean;
  onAuthenticated: (session: AuthSession) => void;
  onLogout: () => void;
  onConsult: () => void;
}

export function HomePage({
  session,
  initialAuthOpen = false,
  onAuthenticated,
  onLogout,
  onConsult,
}: HomePageProps) {
  const [category, setCategory] = useState<CategoryFilter>('all');
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [authOpen, setAuthOpen] = useState(initialAuthOpen);
  const [consultAfterLogin, setConsultAfterLogin] = useState(initialAuthOpen);
  const [selectedProduct, setSelectedProduct] = useState<Product | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    listProducts(category, controller.signal)
      .then(setProducts)
      .catch((reason) => {
        if (reason instanceof DOMException && reason.name === 'AbortError') return;
        setError(reason instanceof Error ? reason.message : '产品加载失败');
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [category, reloadKey]);

  function openAuth(continueToAdvisor = false) {
    setConsultAfterLogin(continueToAdvisor);
    setAuthOpen(true);
  }

  function consult() {
    if (session) {
      onConsult();
      return;
    }
    openAuth(true);
  }

  function browseProducts() {
    document.getElementById('products')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  function authenticated(nextSession: AuthSession) {
    onAuthenticated(nextSession);
    setAuthOpen(false);
    if (consultAfterLogin) onConsult();
    setConsultAfterLogin(false);
  }

  return (
    <div className="page-shell">
      <header className="site-header">
        <div className="site-header__inner">
          <a className="brand" href="/" aria-label="智能保险顾问Agent 首页">
            <Brand />
          </a>
          <nav className="site-nav" aria-label="主导航">
            <a href="#products">产品目录</a>
            <a href="#service">顾问服务</a>
          </nav>
          <div className="site-actions">
            {session ? (
              <>
                <span className="user-name">{session.user.displayName || session.user.username}</span>
                <Button type="text" onClick={onLogout}>退出</Button>
              </>
            ) : (
              <Button type="text" icon={<LoginOutlined />} onClick={() => openAuth()}>
                登录
              </Button>
            )}
          </div>
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero__inner">
            <div className="hero__copy">
              <p className="eyebrow">智能保障规划 / SMART INSURANCE AGENT</p>
              <h1>
                把复杂的保险，
                <br />
                讲清楚。
              </h1>
              <p className="hero__lede">
                从需求梳理到方案确认，顾问会结合你的年龄、预算与已有保障，在多家保险产品之间给出可解释的建议，重要结论都能追溯到条款原文。
              </p>
              <div className="hero__actions">
                <Button type="primary" size="large" icon={<CustomerServiceOutlined />} onClick={consult}>
                  咨询保险顾问
                </Button>
                <Button size="large" onClick={browseProducts}>
                  先看看产品
                </Button>
              </div>
              <p className="hero__note">方案仅为参考，投保前请以保险合同条款为准</p>
            </div>
            <aside className="hero__aside" aria-label="顾问工作方式">
              <p className="eyebrow eyebrow--muted">顾问工作方式</p>
              <ol className="hero__steps">
                <li>
                  <span>01</span>
                  <div>
                    <strong>梳理需求</strong>
                    <p>年龄、职业、预算与已有保障逐项确认</p>
                  </div>
                </li>
                <li>
                  <span>02</span>
                  <div>
                    <strong>横向比较</strong>
                    <p>同类产品放在一起，看清保障范围与限制</p>
                  </div>
                </li>
                <li>
                  <span>03</span>
                  <div>
                    <strong>确认方案</strong>
                    <p>组合建议可保存、可调整，随时继续投保</p>
                  </div>
                </li>
              </ol>
            </aside>
          </div>
        </section>

        <section className="products-section" id="products">
          <div className="products-heading">
            <div>
              <p className="eyebrow">产品目录 / CATALOG</p>
              <h2>保险产品</h2>
              <p>根据保障需求选择合适的产品类型</p>
            </div>
            <span>{loading ? '正在加载' : `共 ${products.length} 款产品`}</span>
          </div>
          <div className="category-filter" aria-label="按保险类型筛选">
            <Segmented<CategoryFilter>
              value={category}
              options={CATEGORY_OPTIONS}
              onChange={setCategory}
            />
          </div>

          {error ? (
            <Alert
              className="products-alert"
              type="error"
              showIcon
              message="产品加载失败"
              description={error}
              action={<Button onClick={() => setReloadKey((value) => value + 1)}>重新加载</Button>}
            />
          ) : null}

          {loading ? (
            <div className="product-grid" aria-label="产品加载中">
              {Array.from({ length: 6 }, (_, index) => (
                <div className="product-skeleton" key={index}><Skeleton active /></div>
              ))}
            </div>
          ) : products.length ? (
            <div className="product-grid">
              {products.map((product) => (
                <ProductCard key={product.id} product={product} onView={setSelectedProduct} />
              ))}
            </div>
          ) : (
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="该类型暂时没有可展示的产品" />
          )}
        </section>

        <section className="principles" id="service">
          <div className="principles__grid">
            <div>
              <span className="principles__index">01</span>
              <h3>多家产品</h3>
              <p>覆盖医疗、重疾、寿险与意外四类常见保障需求。</p>
            </div>
            <div>
              <span className="principles__index">02</span>
              <h3>信息清晰</h3>
              <p>保障范围、限制条件与保费集中展示，减少误读。</p>
            </div>
            <div>
              <span className="principles__index">03</span>
              <h3>顾问协助</h3>
              <p>按预算和家庭结构组合方案，并解释每一个选择。</p>
            </div>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <span>智能保险顾问 Agent</span>
        保险产品信息仅供参考，具体保障责任以保险合同和实际投保页面为准。
      </footer>

      <AuthModal
        open={authOpen}
        onCancel={() => {
          setAuthOpen(false);
          setConsultAfterLogin(false);
        }}
        onSuccess={authenticated}
      />

      <Modal
        open={selectedProduct !== null}
        title={selectedProduct?.name}
        footer={[
          <Button key="close" onClick={() => setSelectedProduct(null)}>关闭</Button>,
          <Button key="consult" type="primary" onClick={consult}>咨询顾问</Button>,
        ]}
        onCancel={() => setSelectedProduct(null)}
        width={620}
      >
        {selectedProduct ? (
          <div className="product-detail">
            <p>{selectedProduct.description}</p>
            <dl>
              <div><dt>承保公司</dt><dd>{selectedProduct.insurer}</dd></div>
              <div><dt>保险类型</dt><dd>{CATEGORY_LABELS[selectedProduct.category]}</dd></div>
              <div><dt>适合人群</dt><dd>{selectedProduct.target_group}</dd></div>
              <div><dt>保费参考</dt><dd>¥{selectedProduct.min_premium.toLocaleString('zh-CN')} 起/年</dd></div>
            </dl>
            <h4>产品亮点</h4>
            <ul>{selectedProduct.highlights.map((item) => <li key={item}>{item}</li>)}</ul>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
