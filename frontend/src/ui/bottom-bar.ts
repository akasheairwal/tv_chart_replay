/**
 * BottomBar — Persistent footer telemetry strip showing live Balance, Equity,
 * Free Margin, Floating PnL, connection status, and Trading Terminal drawer toggle.
 */

import type { AccountSummary } from '../trading/trading-types';

function formatCurrency(val: number): string {
  const num = typeof val === 'number' && !isNaN(val) ? val : 0;
  const absFormatted = Math.abs(num).toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  return num < 0 ? `-$${absFormatted}` : `$${absFormatted}`;
}

export class BottomBar {
  private balEl: HTMLElement | null = null;
  private eqEl: HTMLElement | null = null;
  private freeEl: HTMLElement | null = null;
  private pnlEl: HTMLElement | null = null;
  private statusMsgEl: HTMLElement | null = null;
  private statusDotEl: HTMLElement | null = null;
  private terminalBtn: HTMLButtonElement | null = null;

  constructor(
    private readonly container: HTMLElement,
    private readonly onToggleTerminal?: () => void,
  ) {
    this.render();
  }

  private render(): void {
    this.container.classList?.add('bottom-bar');
    this.container.innerHTML = `
      <div class="bottom-bar-left">
        <button type="button" class="bottom-terminal-toggle" id="bottom-terminal-toggle-btn" title="Toggle Trading Terminal Panel">
          <span class="bottom-terminal-icon">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="3" y="3" width="18" height="18" rx="2"></rect>
              <path d="M3 15h18"></path>
              <path d="M9 15v6"></path>
            </svg>
          </span>
          <span class="bottom-terminal-text">Terminal</span>
        </button>
        <div class="bottom-status-wrap">
          <span class="status-indicator-dot"></span>
          <span id="status-message" class="bottom-status-message">ready</span>
        </div>
      </div>

      <div class="bottom-bar-metrics" id="bottom-bar-metrics">
        <div class="bottom-metric" id="bm-bal" title="Account Balance">
          <span class="bm-label">Balance:</span>
          <span class="bm-value" id="bm-val-bal">$10,000.00</span>
        </div>
        <div class="bm-divider"></div>
        <div class="bottom-metric" id="bm-eq" title="Account Equity">
          <span class="bm-label">Equity:</span>
          <span class="bm-value" id="bm-val-eq">$10,000.00</span>
        </div>
        <div class="bm-divider"></div>
        <div class="bottom-metric" id="bm-free" title="Available Free Margin">
          <span class="bm-label">Free Margin:</span>
          <span class="bm-value" id="bm-val-free">$10,000.00</span>
        </div>
        <div class="bm-divider"></div>
        <div class="bottom-metric" id="bm-pnl" title="Unrealized Floating P&L">
          <span class="bm-label">PnL:</span>
          <span class="bm-value pnl-zero" id="bm-val-pnl">$0.00</span>
        </div>
      </div>
    `;

    this.balEl = this.container.querySelector('#bm-val-bal');
    this.eqEl = this.container.querySelector('#bm-val-eq');
    this.freeEl = this.container.querySelector('#bm-val-free');
    this.pnlEl = this.container.querySelector('#bm-val-pnl');
    this.statusMsgEl = this.container.querySelector('#status-message');
    this.statusDotEl = this.container.querySelector('.status-indicator-dot');
    this.terminalBtn = this.container.querySelector<HTMLButtonElement>('#bottom-terminal-toggle-btn');

    this.terminalBtn?.addEventListener('click', () => {
      this.onToggleTerminal?.();
    });
  }

  update(account: AccountSummary): void {
    const bal = account.balance ?? 0;
    const eq = account.equity ?? bal;
    const free = account.free_margin ?? eq;
    const pnl = account.unrealized_pnl ?? 0;

    if (this.balEl) this.balEl.textContent = formatCurrency(bal);
    if (this.eqEl) this.eqEl.textContent = formatCurrency(eq);
    if (this.freeEl) this.freeEl.textContent = formatCurrency(free);

    if (this.pnlEl) {
      const pct = bal > 0 ? (pnl / bal) * 100 : 0;
      if (pnl > 0) {
        this.pnlEl.textContent = `+${formatCurrency(pnl)} (+${pct.toFixed(2)}%)`;
        this.pnlEl.className = 'bm-value pnl-green';
      } else if (pnl < 0) {
        this.pnlEl.textContent = `${formatCurrency(pnl)} (${pct.toFixed(2)}%)`;
        this.pnlEl.className = 'bm-value pnl-red';
      } else {
        this.pnlEl.textContent = `$0.00 (0.00%)`;
        this.pnlEl.className = 'bm-value pnl-zero';
      }
    }
  }

  setStatus(message: string, state?: 'ok' | 'err'): void {
    if (this.statusMsgEl) {
      this.statusMsgEl.textContent = message;
    }
    if (this.statusDotEl) {
      this.statusDotEl.classList.remove('ok', 'err');
      if (state) {
        this.statusDotEl.classList.add(state);
      }
    }
  }

  setTerminalActive(active: boolean): void {
    this.terminalBtn?.classList.toggle('active', active);
  }
}
