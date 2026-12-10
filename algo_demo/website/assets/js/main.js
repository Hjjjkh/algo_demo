/* ============================================================
   算法演示系统 展示页脚本
   仅实现截图点击放大，无任何外部依赖。
   ============================================================ */

(function () {
  "use strict";

  var lightbox = document.getElementById("lightbox");
  var lightboxImg = document.getElementById("lightbox-img");
  var closeButton = lightbox ? lightbox.querySelector(".lightbox__close") : null;
  var buttons = document.querySelectorAll(".gallery__button");
  var lastTrigger = null;

  if (!lightbox || !lightboxImg || !closeButton) {
    return;
  }

  /**
   * 打开放大弹层。
   * @param {HTMLButtonElement} trigger 触发的按钮
   */
  function openLightbox(trigger) {
    var fullSrc = trigger.getAttribute("data-full");
    var innerImg = trigger.querySelector("img");
    if (!fullSrc || !innerImg) {
      return;
    }
    lightboxImg.src = fullSrc;
    lightboxImg.alt = innerImg.alt || "";
    lastTrigger = trigger;
    lightbox.hidden = false;
    closeButton.focus();
    document.body.style.overflow = "hidden";
  }

  /**
   * 关闭放大弹层，并把焦点还给触发按钮（无障碍要求）。
   */
  function closeLightbox() {
    lightbox.hidden = true;
    lightboxImg.src = "";
    lightboxImg.alt = "";
    document.body.style.overflow = "";
    if (lastTrigger) {
      lastTrigger.focus();
      lastTrigger = null;
    }
  }

  buttons.forEach(function (button) {
    button.addEventListener("click", function () {
      openLightbox(button);
    });
  });

  closeButton.addEventListener("click", closeLightbox);

  // 点击遮罩空白处关闭
  lightbox.addEventListener("click", function (event) {
    if (event.target === lightbox) {
      closeLightbox();
    }
  });

  // Esc 关闭
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !lightbox.hidden) {
      closeLightbox();
    }
  });
})();
