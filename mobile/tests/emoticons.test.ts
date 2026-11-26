import test from "node:test";
import assert from "node:assert/strict";
import {
  emoticons,
  parseEmoticon,
  formatEmoticonMessage,
} from "../src/config/emoticons";
import { ChatService, mockConfig } from "../src/services/mock";

test("emoticon list contains all 24 squirrel emoticons", () => {
  assert.equal(emoticons.length, 24);
  const ids = new Set(emoticons.map((e) => e.id));
  assert.equal(ids.size, 24);
  assert.ok(ids.has("dont_want_to_work"));
  assert.ok(ids.has("done"));
  assert.ok(ids.has("endure"));
  assert.ok(ids.has("resignation"));
});

test("parseEmoticon accurately detects emoticon tags and raw names", () => {
  const byTag = parseEmoticon("[이모티콘: 일하기시러잉]");
  assert.ok(byTag);
  assert.equal(byTag.id, "dont_want_to_work");

  const byEnglishTag = parseEmoticon("[emoticon: done]");
  assert.ok(byEnglishTag);
  assert.equal(byEnglishTag.name, "끝!");

  const byRawName = parseEmoticon("견뎌");
  assert.ok(byRawName);
  assert.equal(byRawName.id, "endure");

  assert.equal(parseEmoticon("그냥 일반 텍스트입니다"), null);
});

test("formatEmoticonMessage formats message into standard tag", () => {
  const item = emoticons.find((e) => e.id === "resignation");
  assert.ok(item);
  assert.equal(formatEmoticonMessage(item), "[이모티콘: 사직서]");
});

test("ChatService responds warmly to emoticons in squirrel and gull voices", async () => {
  mockConfig.delayMs = 1;
  const replyForest = await ChatService.send(
    "session-1",
    "[이모티콘: 일하기시러잉]",
    [],
    "forest",
  );
  assert.match(replyForest.text, /일하기 싫은|도토리|숨/);

  const replyOcean = await ChatService.send(
    "session-2",
    "[이모티콘: 끝!]",
    [],
    "ocean",
  );
  assert.match(replyOcean.text, /항해|날개|짐/);
});
