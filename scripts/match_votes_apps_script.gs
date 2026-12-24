/**
 * Google Apps Script Web App backend for AI Chess Battles special match voting.
 *
 * Bound to Spreadsheet: "AI Chess Battles — Special Match Votes"
 * Spreadsheet ID: 1xR5ggYMqzvmTbeChSMqqvqWpdXHYO2Q2Q4lH52-7jAU
 *
 * Deploy as:
 *   Extensions -> Apps Script -> Deploy -> New deployment -> Web app
 *   - Execute as: Me (agawady@gmail.com)
 *   - Who has access: Anyone
 *
 * Notes:
 * - Tally is private (doGet never returns vote counts; owner reads the Google Sheet directly).
 * - Frontend posts JSON with Content-Type: text/plain;charset=utf-8 to avoid CORS preflight.
 */

const SPREADSHEET_ID = "1xR5ggYMqzvmTbeChSMqqvqWpdXHYO2Q2Q4lH52-7jAU";
const VOTES_SHEET_NAME = "Votes";
const MAX_VOTES_PER_VOTER_24H = 5;
const MAX_TOTAL_ROWS = 10000;
const ID_PATTERN = /^[a-z0-9._-]{2,64}$/;

function sanitizeCell_(value, maxLen) {
  let s = String(value == null ? "" : value)
    .replace(/[\r\n\t]+/g, " ")
    .trim();
  if (s.length > maxLen) {
    s = s.slice(0, maxLen).trim();
  }
  // Prevent spreadsheet formula injection
  if (s && /^[=+\-@]/.test(s)) {
    s = "'" + s;
  }
  return s;
}

function jsonResponse_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doGet() {
  return jsonResponse_({
    ok: true,
    service: "ai-chess-battles-match-votes",
    mode: "private-tally",
  });
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  try {
    if (!lock.tryLock(8000)) {
      return jsonResponse_({ ok: false, error: "Server busy, please try again in a moment." });
    }

    const rawBody = (e && e.postData && e.postData.contents) ? e.postData.contents : "";
    if (!rawBody || rawBody.length > 4096) {
      return jsonResponse_({ ok: false, error: "Invalid request payload." });
    }

    let payload;
    try {
      payload = JSON.parse(rawBody);
    } catch (err) {
      return jsonResponse_({ ok: false, error: "Invalid JSON payload." });
    }

    const modelAId = String(payload.model_a_id || "").trim().toLowerCase();
    const modelBId = String(payload.model_b_id || "").trim().toLowerCase();
    if (!ID_PATTERN.test(modelAId) || !ID_PATTERN.test(modelBId)) {
      return jsonResponse_({ ok: false, error: "Please select two valid AI models." });
    }
    if (modelAId === modelBId) {
      return jsonResponse_({ ok: false, error: "Please choose two different models." });
    }

    const modelAName = sanitizeCell_(payload.model_a_name || modelAId, 80);
    const modelBName = sanitizeCell_(payload.model_b_name || modelBId, 80);
    const note = sanitizeCell_(payload.note || "", 160);
    const voterId = sanitizeCell_(payload.voter_id || "anon", 64);
    const source = sanitizeCell_(payload.source || "aichessbattles.com", 64);

    // Canonical alphabetical ordering so "A vs B" and "B vs A" count as the exact same matchup
    const pair = [
      { id: modelAId, name: modelAName },
      { id: modelBId, name: modelBName },
    ].sort(function (x, y) {
      return x.id < y.id ? -1 : (x.id > y.id ? 1 : 0);
    });
    const matchupKey = pair[0].id + "__vs__" + pair[1].id;
    const matchupLabel = pair[0].name + " vs " + pair[1].name;

    const ss = SpreadsheetApp.openById(SPREADSHEET_ID);
    const sheet = ss.getSheetByName(VOTES_SHEET_NAME);
    if (!sheet) {
      return jsonResponse_({ ok: false, error: "Votes sheet not initialized." });
    }

    const lastRow = sheet.getLastRow();
    if (lastRow >= MAX_TOTAL_ROWS) {
      return jsonResponse_({ ok: false, error: "Voting capacity reached." });
    }

    const now = new Date();
    const cutoffMs = now.getTime() - 24 * 60 * 60 * 1000;

    // Server-side dedupe & 24h rate limit per anonymous voterId
    if (lastRow >= 2 && voterId && voterId !== "anon") {
      const existing = sheet.getRange(2, 1, lastRow - 1, 9).getValues();
      let recentCount = 0;
      for (let i = 0; i < existing.length; i++) {
        const rowTs = existing[i][0];
        const rowKey = String(existing[i][1] || "");
        const rowVoter = String(existing[i][8] || "");
        if (rowVoter === voterId) {
          if (rowKey === matchupKey) {
            return jsonResponse_({
              ok: true,
              duplicate: true,
              matchup: matchupLabel,
              message: "You already voted for " + matchupLabel + "!",
            });
          }
          const parsedMs = rowTs instanceof Date ? rowTs.getTime() : Date.parse(String(rowTs));
          if (!isNaN(parsedMs) && parsedMs >= cutoffMs) {
            recentCount++;
          }
        }
      }
      if (recentCount >= MAX_VOTES_PER_VOTER_24H) {
        return jsonResponse_({
          ok: false,
          error: "You have reached the daily limit of " + MAX_VOTES_PER_VOTER_24H + " match requests. Come back tomorrow!",
        });
      }
    }

    sheet.appendRow([
      now.toISOString(),
      matchupKey,
      matchupLabel,
      modelAName,
      modelBName,
      modelAId,
      modelBId,
      note,
      voterId,
      source,
    ]);

    return jsonResponse_({
      ok: true,
      duplicate: false,
      matchup: matchupLabel,
      message: "Vote recorded for " + matchupLabel + "!",
    });
  } catch (err) {
    return jsonResponse_({ ok: false, error: "Could not record vote: " + String(err) });
  } finally {
    try {
      lock.releaseLock();
    } catch (_) {}
  }
}
