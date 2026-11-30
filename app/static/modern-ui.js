/*
 * Utilitários leves da plataforma web moderna — Cartografia Reconectiva (Marco 2).
 *
 * Responsabilidades (sem dependências externas nem etapas de build):
 * 1. Abrir/fechar modais `<dialog>` nativos na Top Layer (com suporte progressivo a
 *    Invoker Commands `commandfor`/`command` e fallback de clique no backdrop);
 * 2. Substituir `window.confirm()` bloqueante pelo modal acessível `#dialog-confirm`;
 * 3. Exibir toasts de retorno (`popover="manual"`) sem causar salto de layout (CLS);
 * 4. Sincronizar `aria-invalid` com `:user-invalid` após interação para leitores de tela;
 * 5. Preencher automaticamente o campo opcional `actor_name` a partir de `localStorage`
 *    para registrar quem fez cada contribuição na linha do tempo sem exigir login.
 */
(function () {
  'use strict';

  const ACTOR_KEY = 'cartografia_actor_name';
  const supportsCommandInvoker =
    typeof HTMLButtonElement !== 'undefined' &&
    'commandForElement' in HTMLButtonElement.prototype;

  /** Abre um elemento `<dialog>` pelo ID usando a API nativa `showModal()`. */
  function openDialogById(id) {
    const dlg = document.getElementById(id);
    if (!dlg || typeof dlg.showModal !== 'function') return;
    if (!dlg.open) dlg.showModal();
    if (window.lucide) window.lucide.createIcons();
  }

  window.openCartoDialog = openDialogById;

  /** Configura light-dismiss (clique fora da caixa) e abertura automática (`data-auto-open`). */
  function initDialogs() {
    document.querySelectorAll('dialog.carto-dialog').forEach((dlg) => {
      if (dlg.dataset.cartoBound) return;
      dlg.dataset.cartoBound = '1';

      // Fallback para navegadores sem suporte nativo ao atributo `closedby="any"`
      dlg.addEventListener('click', (ev) => {
        if (ev.target === dlg) dlg.close('backdrop');
      });

      if (dlg.dataset.autoOpen === 'true' && !dlg.open) {
        dlg.showModal();
      }
    });
  }

  /** Delegação de cliques para botões declarativos `data-dialog-open` e `data-dialog-close`. */
  document.addEventListener('click', (ev) => {
    const openBtn = ev.target.closest('[data-dialog-open]');
    if (openBtn) {
      if (!(supportsCommandInvoker && openBtn.hasAttribute('commandfor'))) {
        ev.preventDefault();
        openDialogById(openBtn.dataset.dialogOpen);
      }
      return;
    }

    const closeBtn = ev.target.closest('[data-dialog-close]');
    if (closeBtn) {
      if (!(supportsCommandInvoker && closeBtn.hasAttribute('commandfor'))) {
        const parentDlg = closeBtn.closest('dialog');
        if (parentDlg && parentDlg.open) parentDlg.close('button');
      }
    }
  });

  /** Intercepta formulários com `data-confirm` para confirmação acessível via `<dialog>`. */
  let pendingConfirmForm = null;

  document.addEventListener(
    'submit',
    (ev) => {
      const form = ev.target;
      if (!(form instanceof HTMLFormElement)) return;

      // Injeta o nome opcional do pesquisador (salvo no navegador) para auditar a linha do tempo
      const savedActor = (localStorage.getItem(ACTOR_KEY) || '').trim();
      if (savedActor && form.method.toLowerCase() === 'post') {
        let hidden = form.querySelector('input[name="actor_name"]');
        if (!hidden) {
          hidden = document.createElement('input');
          hidden.type = 'hidden';
          hidden.name = 'actor_name';
          form.appendChild(hidden);
        }
        hidden.value = savedActor;
      }

      const msg = form.dataset.confirm;
      if (!msg || form.dataset.confirmed === '1') return;

      const confirmDlg = document.getElementById('dialog-confirm');
      const msgEl = document.getElementById('dialog-confirm-message');
      if (!confirmDlg || !msgEl || typeof confirmDlg.showModal !== 'function') {
        if (!window.confirm(msg)) ev.preventDefault();
        return;
      }

      ev.preventDefault();
      pendingConfirmForm = form;
      msgEl.textContent = msg;
      confirmDlg.showModal();
    },
    true
  );

  function initConfirmDialog() {
    const confirmDlg = document.getElementById('dialog-confirm');
    const okBtn = document.getElementById('dialog-confirm-ok');
    if (!confirmDlg || !okBtn || confirmDlg.dataset.confirmInit) return;
    confirmDlg.dataset.confirmInit = '1';

    okBtn.addEventListener('click', () => {
      confirmDlg.close('confirm');
      if (pendingConfirmForm) {
        const targetForm = pendingConfirmForm;
        pendingConfirmForm = null;
        targetForm.dataset.confirmed = '1';
        targetForm.requestSubmit();
      }
    });

    confirmDlg.addEventListener('close', () => {
      if (confirmDlg.returnValue !== 'confirm') pendingConfirmForm = null;
    });
  }

  /** Exibe toasts de feedback na Top Layer com pausa no hover/foco. */
  function initFlashToasts() {
    document.querySelectorAll('[data-flash-toast]').forEach((toast) => {
      if (toast.dataset.toastInit) return;
      toast.dataset.toastInit = '1';

      try {
        if (typeof toast.showPopover === 'function') toast.showPopover();
      } catch (_err) {
        // Segue com fallback posicionado normalmente
      }

      let timer = null;
      const dismiss = () => {
        try {
          if (typeof toast.hidePopover === 'function') toast.hidePopover();
          else toast.remove();
        } catch (_err) {
          toast.remove();
        }
      };

      const schedule = () => {
        clearTimeout(timer);
        timer = setTimeout(dismiss, 5000);
      };

      schedule();
      toast.addEventListener('pointerenter', () => clearTimeout(timer));
      toast.addEventListener('focusin', () => clearTimeout(timer));
      toast.addEventListener('pointerleave', schedule);
      toast.addEventListener('focusout', schedule);
      toast.querySelector('[data-toast-dismiss]')?.addEventListener('click', dismiss);
    });
  }

  /** Sincroniza `aria-invalid` apenas após interação do usuário (espelhando `:user-invalid`). */
  function syncAriaInvalid(el) {
    if (
      !(
        el instanceof HTMLInputElement ||
        el instanceof HTMLTextAreaElement ||
        el instanceof HTMLSelectElement
      )
    ) {
      return;
    }
    if (el.type === 'hidden' || el.disabled) return;
    if (el.validity.valid) el.removeAttribute('aria-invalid');
    else el.setAttribute('aria-invalid', 'true');
  }

  document.addEventListener(
    'blur',
    (ev) => {
      if (ev.target && ev.target.dataset) {
        ev.target.dataset.interacted = '1';
        syncAriaInvalid(ev.target);
      }
    },
    true
  );

  document.addEventListener(
    'invalid',
    (ev) => {
      if (ev.target && ev.target.dataset) {
        ev.target.dataset.interacted = '1';
        syncAriaInvalid(ev.target);
      }
    },
    true
  );

  document.addEventListener(
    'input',
    (ev) => {
      if (ev.target && ev.target.dataset && ev.target.dataset.interacted === '1') {
        syncAriaInvalid(ev.target);
      }
    },
    true
  );

  /** Campo opcional na barra lateral para lembrar o nome do pesquisador no navegador. */
  function initActorInput() {
    const input = document.getElementById('sidebar-actor-name');
    if (!input || input.dataset.actorBound) return;
    input.dataset.actorBound = '1';
    input.value = localStorage.getItem(ACTOR_KEY) || '';
    input.addEventListener('input', () => {
      localStorage.setItem(ACTOR_KEY, input.value.trim());
    });
  }

  function bootstrapModernUI() {
    initDialogs();
    initConfirmDialog();
    initFlashToasts();
    initActorInput();
    if (window.lucide) window.lucide.createIcons();
  }

  document.addEventListener('DOMContentLoaded', bootstrapModernUI);
  document.addEventListener('htmx:afterSwap', bootstrapModernUI);
})();
