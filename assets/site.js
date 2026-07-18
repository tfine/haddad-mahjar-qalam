(function () {
  "use strict";

  const menuButton = document.querySelector("[data-menu-button]");
  const navigation = document.querySelector("[data-navigation]");
  if (menuButton && navigation) {
    menuButton.addEventListener("click", function () {
      const open = navigation.dataset.open !== "true";
      navigation.dataset.open = String(open);
      menuButton.setAttribute("aria-expanded", String(open));
    });
    navigation.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        navigation.dataset.open = "false";
        menuButton.setAttribute("aria-expanded", "false");
      }
    });
  }

  const requestText = document.querySelector("[data-request-text]");
  const copyButton = document.querySelector("[data-copy-request]");
  const copyStatus = document.querySelector("[data-copy-status]");
  if (requestText && copyButton) {
    copyButton.addEventListener("click", async function () {
      try {
        await navigator.clipboard.writeText(requestText.textContent.trim());
        copyStatus.textContent = "Request copied to your clipboard.";
      } catch (_error) {
        const range = document.createRange();
        range.selectNodeContents(requestText);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        copyStatus.textContent = "Request selected. Copy it from your browser.";
      }
    });
  }

  const contentsDialog = document.querySelector("#reader-contents");
  const openContents = document.querySelector("[data-open-contents]");
  const closeContents = document.querySelector("[data-close-contents]");
  if (contentsDialog && openContents && closeContents) {
    openContents.addEventListener("click", function () { contentsDialog.showModal(); });
    closeContents.addEventListener("click", function () { contentsDialog.close(); });
    contentsDialog.addEventListener("click", function (event) {
      if (event.target.closest("a")) contentsDialog.close();
    });
  }

  const root = document.documentElement;
  let readerSize = Number(localStorage.getItem("haddad-reader-size") || "1.16");
  const setReaderSize = function (size) {
    readerSize = Math.min(1.55, Math.max(.92, size));
    root.style.setProperty("--reader-size", readerSize.toFixed(2) + "rem");
    localStorage.setItem("haddad-reader-size", readerSize.toFixed(2));
  };
  setReaderSize(readerSize);
  const resizeReader = function (difference) {
    updateReader();
    const anchor = sections[activeIndex];
    setReaderSize(readerSize + difference);
    window.requestAnimationFrame(function () { anchor?.scrollIntoView(); });
  };
  document.querySelector("[data-font-smaller]")?.addEventListener("click", function () { resizeReader(-.08); });
  document.querySelector("[data-font-larger]")?.addEventListener("click", function () { resizeReader(.08); });

  const sections = Array.from(document.querySelectorAll(".book-section"));
  const currentChapter = document.querySelector("[data-current-chapter]");
  const previousLink = document.querySelector("[data-previous-chapter]");
  const nextLink = document.querySelector("[data-next-chapter]");
  const progress = document.querySelector("[data-reading-progress]");
  let activeIndex = 0;

  const updateReader = function () {
    if (!sections.length) return;
    const marker = window.scrollY + window.innerHeight * .35;
    for (let index = sections.length - 1; index >= 0; index -= 1) {
      if (sections[index].offsetTop <= marker) {
        activeIndex = index;
        break;
      }
    }
    const section = sections[activeIndex];
    currentChapter.textContent = section.dataset.title;
    if (activeIndex > 0) {
      previousLink.hidden = false;
      previousLink.href = "#" + sections[activeIndex - 1].id;
      previousLink.textContent = "← " + sections[activeIndex - 1].dataset.title;
    } else {
      previousLink.hidden = true;
    }
    if (activeIndex < sections.length - 1) {
      nextLink.hidden = false;
      nextLink.href = "#" + sections[activeIndex + 1].id;
      nextLink.textContent = sections[activeIndex + 1].dataset.title + " →";
    } else {
      nextLink.hidden = true;
    }
    const reader = document.querySelector("#read");
    const distance = Math.max(1, reader.scrollHeight - window.innerHeight);
    const amount = Math.min(1, Math.max(0, (window.scrollY - reader.offsetTop) / distance));
    progress.style.width = (amount * 100).toFixed(2) + "%";
  };

  let ticking = false;
  window.addEventListener("scroll", function () {
    if (!ticking) {
      window.requestAnimationFrame(function () {
        updateReader();
        ticking = false;
      });
      ticking = true;
    }
  }, { passive: true });
  updateReader();
})();
