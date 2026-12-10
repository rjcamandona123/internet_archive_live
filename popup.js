"use strict";

/*
 * Internet Archive Live
 * Cross-browser popup logic.
 *
 * - Uses the `browser` namespace when it exists (Firefox, Safari) and the
 *   `chrome` namespace everywhere else (Chrome, Edge, Brave, Opera, Vivaldi).
 * - Reads the active tab URL from the browser address bar automatically.
 * - Re-reads the address bar at click time so the archive always targets the
 *   page that is currently live, even if the popup stayed open while browsing.
 * - Opens web.archive.org/save/<current-url> exactly as described in index.toml.
 */

(function () {
  "use strict";

  var API =
    typeof globalThis !== "undefined" && globalThis.browser
      ? globalThis.browser
      : globalThis.chrome;

  var ARCHIVE_ENDPOINT = "https://web.archive.org/save/";
  var VISIT_KEY = "internetArchiveLive.visits";

  var urlBox = document.getElementById("urlBox");
  var liveBtn = document.getElementById("liveBtn");
  var refreshBtn = document.getElementById("refreshBtn");
  var statusEl = document.getElementById("status");
  var statusBarText = document.getElementById("statusBarText");
  var hitCount = document.getElementById("hitCount");

  var currentUrl = "";
  var currentTabId = null;
  var busy = false;

  function messageOf(error) {
    return error && error.message ? error.message : String(error);
  }

  function isArchivable(url) {
    return typeof url === "string" && /^https?:\/\//i.test(url);
  }

  function setStatus(text, kind) {
    statusEl.textContent = text;
    if (kind) {
      statusEl.setAttribute("data-kind", kind);
    } else {
      statusEl.removeAttribute("data-kind");
    }
  }

  function setUrlBad(isBad) {
    if (isBad) {
      urlBox.classList.add("is-bad");
    } else {
      urlBox.classList.remove("is-bad");
    }
  }

  function updateVisitorCounter() {
    var visits = 0;
    try {
      visits = Number(window.localStorage.getItem(VISIT_KEY)) || 0;
      visits += 1;
      window.localStorage.setItem(VISIT_KEY, String(visits));
    } catch (error) {
      // localStorage can be unavailable (private mode, browser policy).
      // The counter is decorative, so failing quietly is fine.
    }
    hitCount.textContent = String(visits).padStart(6, "0");
  }

  function renderUrl(url) {
    currentUrl = typeof url === "string" ? url : "";
    urlBox.textContent = currentUrl || "(address unavailable)";
    urlBox.title = currentUrl;

    if (!currentUrl) {
      setUrlBad(true);
      liveBtn.disabled = true;
      setStatus("No address found for this tab. Reload the page and try again.", "warn");
      statusBarText.textContent = "No address";
      return;
    }

    if (!isArchivable(currentUrl)) {
      setUrlBad(true);
      liveBtn.disabled = true;
      setStatus("This page cannot be archived. Open a regular http(s) page first.", "warn");
      statusBarText.textContent = "Unsupported page";
      return;
    }

    setUrlBad(false);
    liveBtn.disabled = false;
    setStatus("Ready to archive the address shown above, live.", "ok");
    statusBarText.textContent = "Ready";
  }

  function showError(message) {
    currentUrl = "";
    urlBox.textContent = "(address unavailable)";
    urlBox.title = "";
    setUrlBad(true);
    liveBtn.disabled = true;
    setStatus(message, "error");
    statusBarText.textContent = "Error";
  }

  function getActiveTab() {
    return API.tabs.query({ active: true, currentWindow: true }).then(function (tabs) {
      return Array.isArray(tabs) ? tabs[0] : undefined;
    });
  }

  function refreshFromAddressBar() {
    if (!API || !API.tabs || typeof API.tabs.query !== "function") {
      showError("The browser tabs API is unavailable in this context.");
      return Promise.resolve();
    }

    return getActiveTab()
      .then(function (tab) {
        if (!tab) {
          showError("Could not find the active tab.");
          return;
        }
        currentTabId = typeof tab.id === "number" ? tab.id : null;
        renderUrl(tab.url);
      })
      .catch(function (error) {
        showError("Could not read the browser address bar: " + messageOf(error));
      });
  }

  function archiveCurrentAddress() {
    if (busy) {
      return;
    }

    busy = true;
    liveBtn.disabled = true;
    setStatus("Reading the browser address bar automatically…", "busy");
    statusBarText.textContent = "Reading address…";

    getActiveTab()
      .then(function (tab) {
        if (!tab) {
          throw new Error("Could not find the active tab.");
        }

        currentTabId = typeof tab.id === "number" ? tab.id : null;
        renderUrl(tab.url);

        if (!isArchivable(currentUrl)) {
          throw new Error("The current address is not an http(s) page.");
        }

        var saveUrl = ARCHIVE_ENDPOINT + currentUrl;
        setStatus("Live! Sending the address bar URL to the Wayback Machine…", "busy");
        statusBarText.textContent = "Contacting archive…";

        return API.tabs.create({ url: saveUrl, active: true }).then(function () {
          setStatus("Live archive started in a new tab.", "ok");
          statusBarText.textContent = "Archiving";
        });
      })
      .catch(function (error) {
        setStatus("Could not archive this page: " + messageOf(error), "error");
        statusBarText.textContent = "Error";
      })
      .then(function () {
        busy = false;
        liveBtn.disabled = !isArchivable(currentUrl);
      });
  }

  function watchAddressBar() {
    if (!API || !API.tabs) {
      return;
    }

    // Keep the popup display in sync while the user browses in the same tab.
    if (API.tabs.onUpdated) {
      API.tabs.onUpdated.addListener(function (tabId, changeInfo, tab) {
        if (tabId !== currentTabId) {
          return;
        }
        if (changeInfo && typeof changeInfo.url === "string") {
          renderUrl(changeInfo.url);
        } else if (
          changeInfo &&
          changeInfo.status === "complete" &&
          tab &&
          typeof tab.url === "string"
        ) {
          renderUrl(tab.url);
        }
      });
    }

    if (API.tabs.onActivated) {
      API.tabs.onActivated.addListener(function () {
        refreshFromAddressBar();
      });
    }
  }

  function init() {
    updateVisitorCounter();
    watchAddressBar();

    liveBtn.addEventListener("click", archiveCurrentAddress);
    refreshBtn.addEventListener("click", function () {
      refreshFromAddressBar();
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && !busy && !liveBtn.disabled) {
        event.preventDefault();
        archiveCurrentAddress();
      }
    });

    refreshFromAddressBar();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
