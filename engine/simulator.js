// SPDX-License-Identifier: AGPL-3.0-only
// Built from Carbon (github.com/crbnos/carbon) by scripts/sync-engine.mjs. Do not edit.

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/utils.mjs
function $2b4dce13dd5a17fa$export$842a2cf37af977e1(amount, numerator) {
  return amount - numerator * Math.floor(amount / numerator);
}

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/GregorianCalendar.mjs
var $3b62074eb05584b2$var$EPOCH = 1721426;
function $3b62074eb05584b2$export$f297eb839006d339(era, year, month, day2) {
  year = $3b62074eb05584b2$export$c36e0ecb2d4fa69d(era, year);
  let y1 = year - 1;
  let monthOffset = -2;
  if (month <= 2) monthOffset = 0;
  else if ($3b62074eb05584b2$export$553d7fa8e3805fc0(year)) monthOffset = -1;
  return $3b62074eb05584b2$var$EPOCH - 1 + 365 * y1 + Math.floor(y1 / 4) - Math.floor(y1 / 100) + Math.floor(y1 / 400) + Math.floor((367 * month - 362) / 12 + monthOffset + day2);
}
function $3b62074eb05584b2$export$553d7fa8e3805fc0(year) {
  return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
}
function $3b62074eb05584b2$export$c36e0ecb2d4fa69d(era, year) {
  return era === "BC" ? 1 - year : year;
}
function $3b62074eb05584b2$export$4475b7e617eb123c(year) {
  let era = "AD";
  if (year <= 0) {
    era = "BC";
    year = 1 - year;
  }
  return [
    era,
    year
  ];
}
var $3b62074eb05584b2$var$daysInMonth = {
  standard: [
    31,
    28,
    31,
    30,
    31,
    30,
    31,
    31,
    30,
    31,
    30,
    31
  ],
  leapyear: [
    31,
    29,
    31,
    30,
    31,
    30,
    31,
    31,
    30,
    31,
    30,
    31
  ]
};
var $3b62074eb05584b2$export$80ee6245ec4f29ec = class {
  fromJulianDay(jd) {
    let jd0 = jd;
    let depoch = jd0 - $3b62074eb05584b2$var$EPOCH;
    let quadricent = Math.floor(depoch / 146097);
    let dqc = (0, $2b4dce13dd5a17fa$export$842a2cf37af977e1)(depoch, 146097);
    let cent = Math.floor(dqc / 36524);
    let dcent = (0, $2b4dce13dd5a17fa$export$842a2cf37af977e1)(dqc, 36524);
    let quad = Math.floor(dcent / 1461);
    let dquad = (0, $2b4dce13dd5a17fa$export$842a2cf37af977e1)(dcent, 1461);
    let yindex = Math.floor(dquad / 365);
    let extendedYear = quadricent * 400 + cent * 100 + quad * 4 + yindex + (cent !== 4 && yindex !== 4 ? 1 : 0);
    let [era, year] = $3b62074eb05584b2$export$4475b7e617eb123c(extendedYear);
    let yearDay = jd0 - $3b62074eb05584b2$export$f297eb839006d339(era, year, 1, 1);
    let leapAdj = 2;
    if (jd0 < $3b62074eb05584b2$export$f297eb839006d339(era, year, 3, 1)) leapAdj = 0;
    else if ($3b62074eb05584b2$export$553d7fa8e3805fc0(year)) leapAdj = 1;
    let month = Math.floor(((yearDay + leapAdj) * 12 + 373) / 367);
    let day2 = jd0 - $3b62074eb05584b2$export$f297eb839006d339(era, year, month, 1) + 1;
    return new (0, $35ea8db9cb2ccb90$export$99faa760c7908e4f)(era, year, month, day2);
  }
  toJulianDay(date) {
    return $3b62074eb05584b2$export$f297eb839006d339(date.era, date.year, date.month, date.day);
  }
  getDaysInMonth(date) {
    return $3b62074eb05584b2$var$daysInMonth[$3b62074eb05584b2$export$553d7fa8e3805fc0(date.year) ? "leapyear" : "standard"][date.month - 1];
  }
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  getMonthsInYear(date) {
    return 12;
  }
  getDaysInYear(date) {
    return $3b62074eb05584b2$export$553d7fa8e3805fc0(date.year) ? 366 : 365;
  }
  getMaximumMonthsInYear() {
    return 12;
  }
  getMaximumDaysInMonth() {
    return 31;
  }
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  getYearsInEra(date) {
    return 9999;
  }
  getEras() {
    return [
      "BC",
      "AD"
    ];
  }
  isInverseEra(date) {
    return date.era === "BC";
  }
  balanceDate(date) {
    if (date.year <= 0) {
      date.era = date.era === "BC" ? "AD" : "BC";
      date.year = 1 - date.year;
    }
  }
  constructor() {
    this.identifier = "gregory";
  }
};

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/weekStartData.mjs
var $2fe286d2fb449abb$export$7a5acbd77d414bd9 = {
  "001": 1,
  AD: 1,
  AE: 6,
  AF: 6,
  AI: 1,
  AL: 1,
  AM: 1,
  AN: 1,
  AR: 1,
  AT: 1,
  AU: 1,
  AX: 1,
  AZ: 1,
  BA: 1,
  BE: 1,
  BG: 1,
  BH: 6,
  BM: 1,
  BN: 1,
  BY: 1,
  CH: 1,
  CL: 1,
  CM: 1,
  CN: 1,
  CR: 1,
  CY: 1,
  CZ: 1,
  DE: 1,
  DJ: 6,
  DK: 1,
  DZ: 6,
  EC: 1,
  EE: 1,
  EG: 6,
  ES: 1,
  FI: 1,
  FJ: 1,
  FO: 1,
  FR: 1,
  GB: 1,
  GE: 1,
  GF: 1,
  GP: 1,
  GR: 1,
  HR: 1,
  HU: 1,
  IE: 1,
  IQ: 6,
  IR: 6,
  IS: 1,
  IT: 1,
  JO: 6,
  KG: 1,
  KW: 6,
  KZ: 1,
  LB: 1,
  LI: 1,
  LK: 1,
  LT: 1,
  LU: 1,
  LV: 1,
  LY: 6,
  MC: 1,
  MD: 1,
  ME: 1,
  MK: 1,
  MN: 1,
  MQ: 1,
  MV: 5,
  MY: 1,
  NL: 1,
  NO: 1,
  NZ: 1,
  OM: 6,
  PL: 1,
  QA: 6,
  RE: 1,
  RO: 1,
  RS: 1,
  RU: 1,
  SD: 6,
  SE: 1,
  SI: 1,
  SK: 1,
  SM: 1,
  SY: 6,
  TJ: 1,
  TM: 1,
  TR: 1,
  UA: 1,
  UY: 1,
  UZ: 1,
  VA: 1,
  VN: 1,
  XK: 1
};

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/queries.mjs
function $14e0f24ef4ac5c92$export$dbc69fd56b53d5e(a, b) {
  var _a_isEqual, _b_isEqual;
  var _a_isEqual1, _ref;
  return (_ref = (_a_isEqual1 = (_a_isEqual = a.isEqual) === null || _a_isEqual === void 0 ? void 0 : _a_isEqual.call(a, b)) !== null && _a_isEqual1 !== void 0 ? _a_isEqual1 : (_b_isEqual = b.isEqual) === null || _b_isEqual === void 0 ? void 0 : _b_isEqual.call(b, a)) !== null && _ref !== void 0 ? _ref : a.identifier === b.identifier;
}
var $14e0f24ef4ac5c92$var$DAY_MAP = {
  sun: 0,
  mon: 1,
  tue: 2,
  wed: 3,
  thu: 4,
  fri: 5,
  sat: 6
};
function $14e0f24ef4ac5c92$export$2061056d06d7cdf7(date, locale, firstDayOfWeek) {
  let julian = date.calendar.toJulianDay(date);
  let weekStart = firstDayOfWeek ? $14e0f24ef4ac5c92$var$DAY_MAP[firstDayOfWeek] : $14e0f24ef4ac5c92$var$getWeekStart(locale);
  let dayOfWeek = Math.ceil(julian + 1 - weekStart) % 7;
  if (dayOfWeek < 0) dayOfWeek += 7;
  return dayOfWeek;
}
function $14e0f24ef4ac5c92$export$68781ddf31c0090f(a, b) {
  return a.calendar.toJulianDay(a) - b.calendar.toJulianDay(b);
}
function $14e0f24ef4ac5c92$export$c19a80a9721b80f6(a, b) {
  return $14e0f24ef4ac5c92$var$timeToMs(a) - $14e0f24ef4ac5c92$var$timeToMs(b);
}
function $14e0f24ef4ac5c92$var$timeToMs(a) {
  return a.hour * 36e5 + a.minute * 6e4 + a.second * 1e3 + a.millisecond;
}
var $14e0f24ef4ac5c92$var$localTimeZone = null;
var $14e0f24ef4ac5c92$var$localTimeZoneOverride = false;
function $14e0f24ef4ac5c92$export$aa8b41735afcabd2() {
  if ($14e0f24ef4ac5c92$var$localTimeZone == null) $14e0f24ef4ac5c92$var$localTimeZone = new Intl.DateTimeFormat().resolvedOptions().timeZone;
  return $14e0f24ef4ac5c92$var$localTimeZone;
}
function $14e0f24ef4ac5c92$export$6ab69b273755230b() {
  return $14e0f24ef4ac5c92$var$localTimeZoneOverride;
}
function $14e0f24ef4ac5c92$export$42c81a444fbfb5d4(date, locale, firstDayOfWeek) {
  let dayOfWeek = $14e0f24ef4ac5c92$export$2061056d06d7cdf7(date, locale, firstDayOfWeek);
  return date.subtract({
    days: dayOfWeek
  });
}
var $14e0f24ef4ac5c92$var$cachedRegions = /* @__PURE__ */ new Map();
var $14e0f24ef4ac5c92$var$cachedWeekInfo = /* @__PURE__ */ new Map();
function $14e0f24ef4ac5c92$var$getRegion(locale) {
  if (Intl.Locale) {
    let region = $14e0f24ef4ac5c92$var$cachedRegions.get(locale);
    if (!region) {
      region = new Intl.Locale(locale).maximize().region;
      if (region) $14e0f24ef4ac5c92$var$cachedRegions.set(locale, region);
    }
    return region;
  }
  let part = locale.split("-")[1];
  return part === "u" ? void 0 : part;
}
function $14e0f24ef4ac5c92$var$getWeekStart(locale) {
  let weekInfo = $14e0f24ef4ac5c92$var$cachedWeekInfo.get(locale);
  if (!weekInfo) {
    if (Intl.Locale) {
      let localeInst = new Intl.Locale(locale);
      if ("getWeekInfo" in localeInst) {
        weekInfo = localeInst.getWeekInfo();
        if (weekInfo) {
          $14e0f24ef4ac5c92$var$cachedWeekInfo.set(locale, weekInfo);
          return weekInfo.firstDay;
        }
      }
    }
    let region = $14e0f24ef4ac5c92$var$getRegion(locale);
    if (locale.includes("-fw-")) {
      let day2 = locale.split("-fw-")[1].split("-")[0];
      if (day2 === "mon") weekInfo = {
        firstDay: 1
      };
      else if (day2 === "tue") weekInfo = {
        firstDay: 2
      };
      else if (day2 === "wed") weekInfo = {
        firstDay: 3
      };
      else if (day2 === "thu") weekInfo = {
        firstDay: 4
      };
      else if (day2 === "fri") weekInfo = {
        firstDay: 5
      };
      else if (day2 === "sat") weekInfo = {
        firstDay: 6
      };
      else weekInfo = {
        firstDay: 0
      };
    } else if (locale.includes("-ca-iso8601")) weekInfo = {
      firstDay: 1
    };
    else weekInfo = {
      firstDay: region ? (0, $2fe286d2fb449abb$export$7a5acbd77d414bd9)[region] || 0 : 0
    };
    $14e0f24ef4ac5c92$var$cachedWeekInfo.set(locale, weekInfo);
  }
  return weekInfo.firstDay;
}

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/conversion.mjs
function $11d87f3f76e88657$export$bd4fb2bc8bb06fb(date) {
  date = $11d87f3f76e88657$export$b4a036af3fc0b032(date, new (0, $3b62074eb05584b2$export$80ee6245ec4f29ec)());
  let year = (0, $3b62074eb05584b2$export$c36e0ecb2d4fa69d)(date.era, date.year);
  return $11d87f3f76e88657$var$epochFromParts(year, date.month, date.day, date.hour, date.minute, date.second, date.millisecond);
}
function $11d87f3f76e88657$var$epochFromParts(year, month, day2, hour, minute, second, millisecond) {
  let date = /* @__PURE__ */ new Date();
  date.setUTCHours(hour, minute, second, millisecond);
  date.setUTCFullYear(year, month - 1, day2);
  return date.getTime();
}
function $11d87f3f76e88657$export$59c99f3515d3493f(ms, timeZone) {
  if (timeZone === "UTC") return 0;
  if (ms > 0 && timeZone === (0, $14e0f24ef4ac5c92$export$aa8b41735afcabd2)() && !(0, $14e0f24ef4ac5c92$export$6ab69b273755230b)()) return new Date(ms).getTimezoneOffset() * -6e4;
  let { year, month, day: day2, hour, minute, second } = $11d87f3f76e88657$var$getTimeZoneParts(ms, timeZone);
  let utc = $11d87f3f76e88657$var$epochFromParts(year, month, day2, hour, minute, second, 0);
  return utc - Math.floor(ms / 1e3) * 1e3;
}
var $11d87f3f76e88657$var$formattersByTimeZone = /* @__PURE__ */ new Map();
function $11d87f3f76e88657$var$getTimeZoneParts(ms, timeZone) {
  let formatter = $11d87f3f76e88657$var$formattersByTimeZone.get(timeZone);
  if (!formatter) {
    formatter = new Intl.DateTimeFormat("en-US", {
      timeZone,
      hour12: false,
      era: "short",
      year: "numeric",
      month: "numeric",
      day: "numeric",
      hour: "numeric",
      minute: "numeric",
      second: "numeric"
    });
    $11d87f3f76e88657$var$formattersByTimeZone.set(timeZone, formatter);
  }
  let parts = formatter.formatToParts(new Date(ms));
  let namedParts = {};
  for (let part of parts) if (part.type !== "literal") namedParts[part.type] = part.value;
  return {
    // Firefox returns B instead of BC... https://bugzilla.mozilla.org/show_bug.cgi?id=1752253
    year: namedParts.era === "BC" || namedParts.era === "B" ? -namedParts.year + 1 : +namedParts.year,
    month: +namedParts.month,
    day: +namedParts.day,
    hour: namedParts.hour === "24" ? 0 : +namedParts.hour,
    minute: +namedParts.minute,
    second: +namedParts.second
  };
}
var $11d87f3f76e88657$var$DAYMILLIS = 864e5;
function $11d87f3f76e88657$var$getValidWallTimes(date, timeZone, earlier, later) {
  let found = earlier === later ? [
    earlier
  ] : [
    earlier,
    later
  ];
  return found.filter((absolute) => $11d87f3f76e88657$var$isValidWallTime(date, timeZone, absolute));
}
function $11d87f3f76e88657$var$isValidWallTime(date, timeZone, absolute) {
  let parts = $11d87f3f76e88657$var$getTimeZoneParts(absolute, timeZone);
  return date.year === parts.year && date.month === parts.month && date.day === parts.day && date.hour === parts.hour && date.minute === parts.minute && date.second === parts.second;
}
function $11d87f3f76e88657$export$5107c82f94518f5c(date, timeZone, disambiguation = "compatible") {
  let dateTime = $11d87f3f76e88657$export$b21e0b124e224484(date);
  if (timeZone === "UTC") return $11d87f3f76e88657$export$bd4fb2bc8bb06fb(dateTime);
  if (timeZone === (0, $14e0f24ef4ac5c92$export$aa8b41735afcabd2)() && disambiguation === "compatible" && !(0, $14e0f24ef4ac5c92$export$6ab69b273755230b)()) {
    dateTime = $11d87f3f76e88657$export$b4a036af3fc0b032(dateTime, new (0, $3b62074eb05584b2$export$80ee6245ec4f29ec)());
    let date2 = /* @__PURE__ */ new Date();
    let year = (0, $3b62074eb05584b2$export$c36e0ecb2d4fa69d)(dateTime.era, dateTime.year);
    date2.setFullYear(year, dateTime.month - 1, dateTime.day);
    date2.setHours(dateTime.hour, dateTime.minute, dateTime.second, dateTime.millisecond);
    return date2.getTime();
  }
  let ms = $11d87f3f76e88657$export$bd4fb2bc8bb06fb(dateTime);
  let offsetBefore = $11d87f3f76e88657$export$59c99f3515d3493f(ms - $11d87f3f76e88657$var$DAYMILLIS, timeZone);
  let offsetAfter = $11d87f3f76e88657$export$59c99f3515d3493f(ms + $11d87f3f76e88657$var$DAYMILLIS, timeZone);
  let valid = $11d87f3f76e88657$var$getValidWallTimes(dateTime, timeZone, ms - offsetBefore, ms - offsetAfter);
  if (valid.length === 1) return valid[0];
  if (valid.length > 1) switch (disambiguation) {
    // 'compatible' means 'earlier' for "fall back" transitions
    case "compatible":
    case "earlier":
      return valid[0];
    case "later":
      return valid[valid.length - 1];
    case "reject":
      throw new RangeError("Multiple possible absolute times found");
  }
  switch (disambiguation) {
    case "earlier":
      return Math.min(ms - offsetBefore, ms - offsetAfter);
    // 'compatible' means 'later' for "spring forward" transitions
    case "compatible":
    case "later":
      return Math.max(ms - offsetBefore, ms - offsetAfter);
    case "reject":
      throw new RangeError("No such absolute time found");
  }
}
function $11d87f3f76e88657$export$e67a095c620b86fe(dateTime, timeZone, disambiguation = "compatible") {
  return new Date($11d87f3f76e88657$export$5107c82f94518f5c(dateTime, timeZone, disambiguation));
}
function $11d87f3f76e88657$export$1b96692a1ba042ac(ms, timeZone) {
  let offset = $11d87f3f76e88657$export$59c99f3515d3493f(ms, timeZone);
  let date = new Date(ms + offset);
  let year = date.getUTCFullYear();
  let month = date.getUTCMonth() + 1;
  let day2 = date.getUTCDate();
  let hour = date.getUTCHours();
  let minute = date.getUTCMinutes();
  let second = date.getUTCSeconds();
  let millisecond = date.getUTCMilliseconds();
  return new (0, $35ea8db9cb2ccb90$export$d3b7288e7994edea)(year < 1 ? "BC" : "AD", year < 1 ? -year + 1 : year, month, day2, timeZone, offset, hour, minute, second, millisecond);
}
function $11d87f3f76e88657$export$93522d1a439f3617(dateTime) {
  return new (0, $35ea8db9cb2ccb90$export$99faa760c7908e4f)(dateTime.calendar, dateTime.era, dateTime.year, dateTime.month, dateTime.day);
}
function $11d87f3f76e88657$export$b21e0b124e224484(date, time) {
  let hour = 0, minute = 0, second = 0, millisecond = 0;
  if ("timeZone" in date) ({ hour, minute, second, millisecond } = date);
  else if ("hour" in date && !time) return date;
  if (time) ({ hour, minute, second, millisecond } = time);
  return new (0, $35ea8db9cb2ccb90$export$ca871e8dbb80966f)(date.calendar, date.era, date.year, date.month, date.day, hour, minute, second, millisecond);
}
function $11d87f3f76e88657$export$b4a036af3fc0b032(date, calendar) {
  if ((0, $14e0f24ef4ac5c92$export$dbc69fd56b53d5e)(date.calendar, calendar)) return date;
  let calendarDate = calendar.fromJulianDay(date.calendar.toJulianDay(date));
  let copy = date.copy();
  copy.calendar = calendar;
  copy.era = calendarDate.era;
  copy.year = calendarDate.year;
  copy.month = calendarDate.month;
  copy.day = calendarDate.day;
  (0, $735220c2d4774dd3$export$c4e2ecac49351ef2)(copy);
  return copy;
}
function $11d87f3f76e88657$export$84c95a83c799e074(date, timeZone, disambiguation) {
  if (date instanceof (0, $35ea8db9cb2ccb90$export$d3b7288e7994edea)) {
    if (date.timeZone === timeZone) return date;
    return $11d87f3f76e88657$export$538b00033cc11c75(date, timeZone);
  }
  let ms = $11d87f3f76e88657$export$5107c82f94518f5c(date, timeZone, disambiguation);
  return $11d87f3f76e88657$export$1b96692a1ba042ac(ms, timeZone);
}
function $11d87f3f76e88657$export$83aac07b4c37b25(date) {
  let ms = $11d87f3f76e88657$export$bd4fb2bc8bb06fb(date) - date.offset;
  return new Date(ms);
}
function $11d87f3f76e88657$export$538b00033cc11c75(date, timeZone) {
  let ms = $11d87f3f76e88657$export$bd4fb2bc8bb06fb(date) - date.offset;
  return $11d87f3f76e88657$export$b4a036af3fc0b032($11d87f3f76e88657$export$1b96692a1ba042ac(ms, timeZone), date.calendar);
}

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/manipulation.mjs
var $735220c2d4774dd3$var$ONE_HOUR = 36e5;
function $735220c2d4774dd3$export$e16d8520af44a096(date, duration2) {
  let mutableDate = date.copy();
  let days = "hour" in mutableDate ? $735220c2d4774dd3$var$addTimeFields(mutableDate, duration2) : 0;
  $735220c2d4774dd3$var$addYears(mutableDate, duration2.years || 0);
  if (mutableDate.calendar.balanceYearMonth) mutableDate.calendar.balanceYearMonth(mutableDate, date);
  mutableDate.month += duration2.months || 0;
  $735220c2d4774dd3$var$balanceYearMonth(mutableDate);
  $735220c2d4774dd3$var$constrainMonthDay(mutableDate);
  mutableDate.day += (duration2.weeks || 0) * 7;
  mutableDate.day += duration2.days || 0;
  mutableDate.day += days;
  $735220c2d4774dd3$var$balanceDay(mutableDate);
  if (mutableDate.calendar.balanceDate) mutableDate.calendar.balanceDate(mutableDate);
  if (mutableDate.year < 1) {
    mutableDate.year = 1;
    mutableDate.month = 1;
    mutableDate.day = 1;
  }
  let maxYear = mutableDate.calendar.getYearsInEra(mutableDate);
  if (mutableDate.year > maxYear) {
    var _mutableDate_calendar_isInverseEra, _mutableDate_calendar;
    let isInverseEra = (_mutableDate_calendar_isInverseEra = (_mutableDate_calendar = mutableDate.calendar).isInverseEra) === null || _mutableDate_calendar_isInverseEra === void 0 ? void 0 : _mutableDate_calendar_isInverseEra.call(_mutableDate_calendar, mutableDate);
    mutableDate.year = maxYear;
    mutableDate.month = isInverseEra ? 1 : mutableDate.calendar.getMonthsInYear(mutableDate);
    mutableDate.day = isInverseEra ? 1 : mutableDate.calendar.getDaysInMonth(mutableDate);
  }
  if (mutableDate.month < 1) {
    mutableDate.month = 1;
    mutableDate.day = 1;
  }
  let maxMonth = mutableDate.calendar.getMonthsInYear(mutableDate);
  if (mutableDate.month > maxMonth) {
    mutableDate.month = maxMonth;
    mutableDate.day = mutableDate.calendar.getDaysInMonth(mutableDate);
  }
  mutableDate.day = Math.max(1, Math.min(mutableDate.calendar.getDaysInMonth(mutableDate), mutableDate.day));
  return mutableDate;
}
function $735220c2d4774dd3$var$addYears(date, years) {
  var _date_calendar_isInverseEra, _date_calendar;
  if ((_date_calendar_isInverseEra = (_date_calendar = date.calendar).isInverseEra) === null || _date_calendar_isInverseEra === void 0 ? void 0 : _date_calendar_isInverseEra.call(_date_calendar, date)) years = -years;
  date.year += years;
}
function $735220c2d4774dd3$var$balanceYearMonth(date) {
  while (date.month < 1) {
    $735220c2d4774dd3$var$addYears(date, -1);
    date.month += date.calendar.getMonthsInYear(date);
  }
  let monthsInYear = 0;
  while (date.month > (monthsInYear = date.calendar.getMonthsInYear(date))) {
    date.month -= monthsInYear;
    $735220c2d4774dd3$var$addYears(date, 1);
  }
}
function $735220c2d4774dd3$var$balanceDay(date) {
  while (date.day < 1) {
    date.month--;
    $735220c2d4774dd3$var$balanceYearMonth(date);
    date.day += date.calendar.getDaysInMonth(date);
  }
  while (date.day > date.calendar.getDaysInMonth(date)) {
    date.day -= date.calendar.getDaysInMonth(date);
    date.month++;
    $735220c2d4774dd3$var$balanceYearMonth(date);
  }
}
function $735220c2d4774dd3$var$constrainMonthDay(date) {
  date.month = Math.max(1, Math.min(date.calendar.getMonthsInYear(date), date.month));
  date.day = Math.max(1, Math.min(date.calendar.getDaysInMonth(date), date.day));
}
function $735220c2d4774dd3$export$c4e2ecac49351ef2(date) {
  if (date.calendar.constrainDate) date.calendar.constrainDate(date);
  date.year = Math.max(1, Math.min(date.calendar.getYearsInEra(date), date.year));
  $735220c2d4774dd3$var$constrainMonthDay(date);
}
function $735220c2d4774dd3$export$3e2544e88a25bff8(duration2) {
  let inverseDuration = {};
  for (let key in duration2) if (typeof duration2[key] === "number") inverseDuration[key] = -duration2[key];
  return inverseDuration;
}
function $735220c2d4774dd3$export$4e2d2ead65e5f7e3(date, duration2) {
  return $735220c2d4774dd3$export$e16d8520af44a096(date, $735220c2d4774dd3$export$3e2544e88a25bff8(duration2));
}
function $735220c2d4774dd3$export$adaa4cf7ef1b65be(date, fields) {
  let mutableDate = date.copy();
  if (fields.era != null) mutableDate.era = fields.era;
  if (fields.year != null) mutableDate.year = fields.year;
  if (fields.month != null) mutableDate.month = fields.month;
  if (fields.day != null) mutableDate.day = fields.day;
  $735220c2d4774dd3$export$c4e2ecac49351ef2(mutableDate);
  return mutableDate;
}
function $735220c2d4774dd3$export$e5d5e1c1822b6e56(value, fields) {
  let mutableValue = value.copy();
  if (fields.hour != null) mutableValue.hour = fields.hour;
  if (fields.minute != null) mutableValue.minute = fields.minute;
  if (fields.second != null) mutableValue.second = fields.second;
  if (fields.millisecond != null) mutableValue.millisecond = fields.millisecond;
  $735220c2d4774dd3$export$7555de1e070510cb(mutableValue);
  return mutableValue;
}
function $735220c2d4774dd3$var$balanceTime(time) {
  time.second += Math.floor(time.millisecond / 1e3);
  time.millisecond = $735220c2d4774dd3$var$nonNegativeMod(time.millisecond, 1e3);
  time.minute += Math.floor(time.second / 60);
  time.second = $735220c2d4774dd3$var$nonNegativeMod(time.second, 60);
  time.hour += Math.floor(time.minute / 60);
  time.minute = $735220c2d4774dd3$var$nonNegativeMod(time.minute, 60);
  let days = Math.floor(time.hour / 24);
  time.hour = $735220c2d4774dd3$var$nonNegativeMod(time.hour, 24);
  return days;
}
function $735220c2d4774dd3$export$7555de1e070510cb(time) {
  time.millisecond = Math.max(0, Math.min(time.millisecond, 1e3));
  time.second = Math.max(0, Math.min(time.second, 59));
  time.minute = Math.max(0, Math.min(time.minute, 59));
  time.hour = Math.max(0, Math.min(time.hour, 23));
}
function $735220c2d4774dd3$var$nonNegativeMod(a, b) {
  let result = a % b;
  if (result < 0) result += b;
  return result;
}
function $735220c2d4774dd3$var$addTimeFields(time, duration2) {
  time.hour += duration2.hours || 0;
  time.minute += duration2.minutes || 0;
  time.second += duration2.seconds || 0;
  time.millisecond += duration2.milliseconds || 0;
  return $735220c2d4774dd3$var$balanceTime(time);
}
function $735220c2d4774dd3$export$d52ced6badfb9a4c(value, field, amount, options) {
  let mutable = value.copy();
  switch (field) {
    case "era": {
      let eras = value.calendar.getEras();
      let eraIndex = eras.indexOf(value.era);
      if (eraIndex < 0) throw new Error("Invalid era: " + value.era);
      eraIndex = $735220c2d4774dd3$var$cycleValue(eraIndex, amount, 0, eras.length - 1, options === null || options === void 0 ? void 0 : options.round);
      mutable.era = eras[eraIndex];
      $735220c2d4774dd3$export$c4e2ecac49351ef2(mutable);
      break;
    }
    case "year":
      var _mutable_calendar_isInverseEra, _mutable_calendar;
      if ((_mutable_calendar_isInverseEra = (_mutable_calendar = mutable.calendar).isInverseEra) === null || _mutable_calendar_isInverseEra === void 0 ? void 0 : _mutable_calendar_isInverseEra.call(_mutable_calendar, mutable)) amount = -amount;
      mutable.year = $735220c2d4774dd3$var$cycleValue(value.year, amount, -Infinity, 9999, options === null || options === void 0 ? void 0 : options.round);
      if (mutable.year === -Infinity) mutable.year = 1;
      if (mutable.calendar.balanceYearMonth) mutable.calendar.balanceYearMonth(mutable, value);
      break;
    case "month":
      mutable.month = $735220c2d4774dd3$var$cycleValue(value.month, amount, 1, value.calendar.getMonthsInYear(value), options === null || options === void 0 ? void 0 : options.round);
      break;
    case "day":
      mutable.day = $735220c2d4774dd3$var$cycleValue(value.day, amount, 1, value.calendar.getDaysInMonth(value), options === null || options === void 0 ? void 0 : options.round);
      break;
    default:
      throw new Error("Unsupported field " + field);
  }
  if (value.calendar.balanceDate) value.calendar.balanceDate(mutable);
  $735220c2d4774dd3$export$c4e2ecac49351ef2(mutable);
  return mutable;
}
function $735220c2d4774dd3$export$dd02b3e0007dfe28(value, field, amount, options) {
  let mutable = value.copy();
  switch (field) {
    case "hour": {
      let hours2 = value.hour;
      let min = 0;
      let max = 23;
      if ((options === null || options === void 0 ? void 0 : options.hourCycle) === 12) {
        let isPM = hours2 >= 12;
        min = isPM ? 12 : 0;
        max = isPM ? 23 : 11;
      }
      mutable.hour = $735220c2d4774dd3$var$cycleValue(hours2, amount, min, max, options === null || options === void 0 ? void 0 : options.round);
      break;
    }
    case "minute":
      mutable.minute = $735220c2d4774dd3$var$cycleValue(value.minute, amount, 0, 59, options === null || options === void 0 ? void 0 : options.round);
      break;
    case "second":
      mutable.second = $735220c2d4774dd3$var$cycleValue(value.second, amount, 0, 59, options === null || options === void 0 ? void 0 : options.round);
      break;
    case "millisecond":
      mutable.millisecond = $735220c2d4774dd3$var$cycleValue(value.millisecond, amount, 0, 999, options === null || options === void 0 ? void 0 : options.round);
      break;
    default:
      throw new Error("Unsupported field " + field);
  }
  return mutable;
}
function $735220c2d4774dd3$var$cycleValue(value, amount, min, max, round2 = false) {
  if (round2) {
    value += Math.sign(amount);
    if (value < min) value = max;
    let div = Math.abs(amount);
    if (amount > 0) value = Math.ceil(value / div) * div;
    else value = Math.floor(value / div) * div;
    if (value > max) value = min;
  } else {
    value += amount;
    if (value < min) value = max - (min - value - 1);
    else if (value > max) value = min + (value - max - 1);
  }
  return value;
}
function $735220c2d4774dd3$export$96b1d28349274637(dateTime, duration2) {
  let ms;
  if (duration2.years != null && duration2.years !== 0 || duration2.months != null && duration2.months !== 0 || duration2.weeks != null && duration2.weeks !== 0 || duration2.days != null && duration2.days !== 0) {
    let res2 = $735220c2d4774dd3$export$e16d8520af44a096((0, $11d87f3f76e88657$export$b21e0b124e224484)(dateTime), {
      years: duration2.years,
      months: duration2.months,
      weeks: duration2.weeks,
      days: duration2.days
    });
    ms = (0, $11d87f3f76e88657$export$5107c82f94518f5c)(res2, dateTime.timeZone);
  } else
    ms = (0, $11d87f3f76e88657$export$bd4fb2bc8bb06fb)(dateTime) - dateTime.offset;
  ms += duration2.milliseconds || 0;
  ms += (duration2.seconds || 0) * 1e3;
  ms += (duration2.minutes || 0) * 6e4;
  ms += (duration2.hours || 0) * 36e5;
  let res = (0, $11d87f3f76e88657$export$1b96692a1ba042ac)(ms, dateTime.timeZone);
  return (0, $11d87f3f76e88657$export$b4a036af3fc0b032)(res, dateTime.calendar);
}
function $735220c2d4774dd3$export$6814caac34ca03c7(dateTime, duration2) {
  return $735220c2d4774dd3$export$96b1d28349274637(dateTime, $735220c2d4774dd3$export$3e2544e88a25bff8(duration2));
}
function $735220c2d4774dd3$export$9a297d111fc86b79(dateTime, field, amount, options) {
  switch (field) {
    case "hour": {
      let min = 0;
      let max = 23;
      if ((options === null || options === void 0 ? void 0 : options.hourCycle) === 12) {
        let isPM = dateTime.hour >= 12;
        min = isPM ? 12 : 0;
        max = isPM ? 23 : 11;
      }
      let plainDateTime = (0, $11d87f3f76e88657$export$b21e0b124e224484)(dateTime);
      let minDate = (0, $11d87f3f76e88657$export$b4a036af3fc0b032)($735220c2d4774dd3$export$e5d5e1c1822b6e56(plainDateTime, {
        hour: min
      }), new (0, $3b62074eb05584b2$export$80ee6245ec4f29ec)());
      let minAbsolute = [
        (0, $11d87f3f76e88657$export$5107c82f94518f5c)(minDate, dateTime.timeZone, "earlier"),
        (0, $11d87f3f76e88657$export$5107c82f94518f5c)(minDate, dateTime.timeZone, "later")
      ].filter((ms2) => (0, $11d87f3f76e88657$export$1b96692a1ba042ac)(ms2, dateTime.timeZone).day === minDate.day)[0];
      let maxDate = (0, $11d87f3f76e88657$export$b4a036af3fc0b032)($735220c2d4774dd3$export$e5d5e1c1822b6e56(plainDateTime, {
        hour: max
      }), new (0, $3b62074eb05584b2$export$80ee6245ec4f29ec)());
      let maxAbsolute = [
        (0, $11d87f3f76e88657$export$5107c82f94518f5c)(maxDate, dateTime.timeZone, "earlier"),
        (0, $11d87f3f76e88657$export$5107c82f94518f5c)(maxDate, dateTime.timeZone, "later")
      ].filter((ms2) => (0, $11d87f3f76e88657$export$1b96692a1ba042ac)(ms2, dateTime.timeZone).day === maxDate.day).pop();
      let ms = (0, $11d87f3f76e88657$export$bd4fb2bc8bb06fb)(dateTime) - dateTime.offset;
      let hours2 = Math.floor(ms / $735220c2d4774dd3$var$ONE_HOUR);
      let remainder = ms % $735220c2d4774dd3$var$ONE_HOUR;
      ms = $735220c2d4774dd3$var$cycleValue(hours2, amount, Math.floor(minAbsolute / $735220c2d4774dd3$var$ONE_HOUR), Math.floor(maxAbsolute / $735220c2d4774dd3$var$ONE_HOUR), options === null || options === void 0 ? void 0 : options.round) * $735220c2d4774dd3$var$ONE_HOUR + remainder;
      return (0, $11d87f3f76e88657$export$b4a036af3fc0b032)((0, $11d87f3f76e88657$export$1b96692a1ba042ac)(ms, dateTime.timeZone), dateTime.calendar);
    }
    case "minute":
    case "second":
    case "millisecond":
      return $735220c2d4774dd3$export$dd02b3e0007dfe28(dateTime, field, amount, options);
    case "era":
    case "year":
    case "month":
    case "day": {
      let res = $735220c2d4774dd3$export$d52ced6badfb9a4c((0, $11d87f3f76e88657$export$b21e0b124e224484)(dateTime), field, amount, options);
      let ms = (0, $11d87f3f76e88657$export$5107c82f94518f5c)(res, dateTime.timeZone);
      return (0, $11d87f3f76e88657$export$b4a036af3fc0b032)((0, $11d87f3f76e88657$export$1b96692a1ba042ac)(ms, dateTime.timeZone), dateTime.calendar);
    }
    default:
      throw new Error("Unsupported field " + field);
  }
}
function $735220c2d4774dd3$export$31b5430eb18be4f8(dateTime, fields, disambiguation) {
  let plainDateTime = (0, $11d87f3f76e88657$export$b21e0b124e224484)(dateTime);
  let res = $735220c2d4774dd3$export$e5d5e1c1822b6e56($735220c2d4774dd3$export$adaa4cf7ef1b65be(plainDateTime, fields), fields);
  if (res.compare(plainDateTime) === 0) return dateTime;
  let ms = (0, $11d87f3f76e88657$export$5107c82f94518f5c)(res, dateTime.timeZone, disambiguation);
  return (0, $11d87f3f76e88657$export$b4a036af3fc0b032)((0, $11d87f3f76e88657$export$1b96692a1ba042ac)(ms, dateTime.timeZone), dateTime.calendar);
}

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/string.mjs
var $fae977aafc393c5c$var$DATE_RE = /^([+-]\d{6}|\d{4})-(\d{2})-(\d{2})$/;
var $fae977aafc393c5c$var$ABSOLUTE_RE = /^([+-]\d{6}|\d{4})-(\d{2})-(\d{2})(?:T(\d{2}))?(?::(\d{2}))?(?::(\d{2}))?(\.\d+)?(?:(?:([+-]\d{2})(?::?(\d{2}))?)|Z)$/;
var $fae977aafc393c5c$var$requiredDurationTimeGroups = [
  "hours",
  "minutes",
  "seconds"
];
var $fae977aafc393c5c$var$requiredDurationGroups = [
  "years",
  "months",
  "weeks",
  "days",
  ...$fae977aafc393c5c$var$requiredDurationTimeGroups
];
function $fae977aafc393c5c$export$6b862160d295c8e(value) {
  let m = value.match($fae977aafc393c5c$var$DATE_RE);
  if (!m) {
    if ($fae977aafc393c5c$var$ABSOLUTE_RE.test(value)) throw new Error(`Invalid ISO 8601 date string: ${value}. Use parseAbsolute() instead.`);
    throw new Error("Invalid ISO 8601 date string: " + value);
  }
  let date = new (0, $35ea8db9cb2ccb90$export$99faa760c7908e4f)($fae977aafc393c5c$var$parseNumber(m[1], 0, 9999), $fae977aafc393c5c$var$parseNumber(m[2], 1, 12), 1);
  date.day = $fae977aafc393c5c$var$parseNumber(m[3], 1, date.calendar.getDaysInMonth(date));
  return date;
}
function $fae977aafc393c5c$export$5adfdab05168c219(value, timeZone) {
  let m = value.match($fae977aafc393c5c$var$ABSOLUTE_RE);
  if (!m) throw new Error("Invalid ISO 8601 date time string: " + value);
  let year = $fae977aafc393c5c$var$parseNumber(m[1], -9999, 9999);
  let era = year < 1 ? "BC" : "AD";
  let date = new (0, $35ea8db9cb2ccb90$export$d3b7288e7994edea)(era, year < 1 ? -year + 1 : year, $fae977aafc393c5c$var$parseNumber(m[2], 1, 12), 1, timeZone, 0, m[4] ? $fae977aafc393c5c$var$parseNumber(m[4], 0, 23) : 0, m[5] ? $fae977aafc393c5c$var$parseNumber(m[5], 0, 59) : 0, m[6] ? $fae977aafc393c5c$var$parseNumber(m[6], 0, 59) : 0, m[7] ? $fae977aafc393c5c$var$parseNumber(m[7], 0, Infinity) * 1e3 : 0);
  date.day = $fae977aafc393c5c$var$parseNumber(m[3], 0, date.calendar.getDaysInMonth(date));
  var _m_;
  if (m[8]) date.offset = $fae977aafc393c5c$var$parseNumber(m[8], -23, 23) * 36e5 + $fae977aafc393c5c$var$parseNumber((_m_ = m[9]) !== null && _m_ !== void 0 ? _m_ : "0", 0, 59) * 6e4;
  return (0, $11d87f3f76e88657$export$538b00033cc11c75)(date, timeZone);
}
function $fae977aafc393c5c$var$parseNumber(value, min, max) {
  let val = Number(value);
  if (val < min || val > max) throw new RangeError(`Value out of range: ${min} <= ${val} <= ${max}`);
  return val;
}
function $fae977aafc393c5c$export$f59dee82248f5ad4(time) {
  return `${String(time.hour).padStart(2, "0")}:${String(time.minute).padStart(2, "0")}:${String(time.second).padStart(2, "0")}${time.millisecond ? String(time.millisecond / 1e3).slice(1) : ""}`;
}
function $fae977aafc393c5c$export$60dfd74aa96791bd(date) {
  let gregorianDate = (0, $11d87f3f76e88657$export$b4a036af3fc0b032)(date, new (0, $3b62074eb05584b2$export$80ee6245ec4f29ec)());
  let year;
  if (gregorianDate.era === "BC") year = gregorianDate.year === 1 ? "0000" : "-" + String(Math.abs(1 - gregorianDate.year)).padStart(6, "00");
  else year = String(gregorianDate.year).padStart(4, "0");
  return `${year}-${String(gregorianDate.month).padStart(2, "0")}-${String(gregorianDate.day).padStart(2, "0")}`;
}
function $fae977aafc393c5c$export$4223de14708adc63(date) {
  return `${$fae977aafc393c5c$export$60dfd74aa96791bd(date)}T${$fae977aafc393c5c$export$f59dee82248f5ad4(date)}`;
}
function $fae977aafc393c5c$var$offsetToString(offset) {
  let sign = Math.sign(offset) < 0 ? "-" : "+";
  offset = Math.abs(offset);
  let offsetHours = Math.floor(offset / 36e5);
  let offsetMinutes = Math.floor(offset % 36e5 / 6e4);
  let offsetSeconds = Math.floor(offset % 36e5 % 6e4 / 1e3);
  let stringOffset = `${sign}${String(offsetHours).padStart(2, "0")}:${String(offsetMinutes).padStart(2, "0")}`;
  if (offsetSeconds !== 0) stringOffset += `:${String(offsetSeconds).padStart(2, "0")}`;
  return stringOffset;
}
function $fae977aafc393c5c$export$bf79f1ebf4b18792(date) {
  return `${$fae977aafc393c5c$export$4223de14708adc63(date)}${$fae977aafc393c5c$var$offsetToString(date.offset)}[${date.timeZone}]`;
}

// ../../carbon-org/carbon/node_modules/.pnpm/@swc+helpers@0.5.23/node_modules/@swc/helpers/esm/_check_private_redeclaration.js
function _check_private_redeclaration(obj, privateCollection) {
  if (privateCollection.has(obj)) {
    throw new TypeError("Cannot initialize the same private elements twice on an object");
  }
}

// ../../carbon-org/carbon/node_modules/.pnpm/@swc+helpers@0.5.23/node_modules/@swc/helpers/esm/_class_private_field_init.js
function _class_private_field_init(obj, privateMap, value) {
  _check_private_redeclaration(obj, privateMap);
  privateMap.set(obj, value);
}

// ../../carbon-org/carbon/node_modules/.pnpm/@internationalized+date@3.12.0/node_modules/@internationalized/date/dist/CalendarDate.mjs
function $35ea8db9cb2ccb90$var$shiftArgs(args) {
  let calendar = typeof args[0] === "object" ? args.shift() : new (0, $3b62074eb05584b2$export$80ee6245ec4f29ec)();
  let era;
  if (typeof args[0] === "string") era = args.shift();
  else {
    let eras = calendar.getEras();
    era = eras[eras.length - 1];
  }
  let year = args.shift();
  let month = args.shift();
  let day2 = args.shift();
  return [
    calendar,
    era,
    year,
    month,
    day2
  ];
}
var $35ea8db9cb2ccb90$var$_type = /* @__PURE__ */ new WeakMap();
var $35ea8db9cb2ccb90$export$99faa760c7908e4f = class _$35ea8db9cb2ccb90$export$99faa760c7908e4f {
  /** Returns a copy of this date. */
  copy() {
    if (this.era) return new _$35ea8db9cb2ccb90$export$99faa760c7908e4f(this.calendar, this.era, this.year, this.month, this.day);
    else return new _$35ea8db9cb2ccb90$export$99faa760c7908e4f(this.calendar, this.year, this.month, this.day);
  }
  /** Returns a new `CalendarDate` with the given duration added to it. */
  add(duration2) {
    return (0, $735220c2d4774dd3$export$e16d8520af44a096)(this, duration2);
  }
  /** Returns a new `CalendarDate` with the given duration subtracted from it. */
  subtract(duration2) {
    return (0, $735220c2d4774dd3$export$4e2d2ead65e5f7e3)(this, duration2);
  }
  /** Returns a new `CalendarDate` with the given fields set to the provided values. Other fields will be constrained accordingly. */
  set(fields) {
    return (0, $735220c2d4774dd3$export$adaa4cf7ef1b65be)(this, fields);
  }
  /**
  * Returns a new `CalendarDate` with the given field adjusted by a specified amount.
  * When the resulting value reaches the limits of the field, it wraps around.
  */
  cycle(field, amount, options) {
    return (0, $735220c2d4774dd3$export$d52ced6badfb9a4c)(this, field, amount, options);
  }
  /** Converts the date to a native JavaScript Date object, with the time set to midnight in the given time zone. */
  toDate(timeZone) {
    return (0, $11d87f3f76e88657$export$e67a095c620b86fe)(this, timeZone);
  }
  /** Converts the date to an ISO 8601 formatted string. */
  toString() {
    return (0, $fae977aafc393c5c$export$60dfd74aa96791bd)(this);
  }
  /** Compares this date with another. A negative result indicates that this date is before the given one, and a positive date indicates that it is after. */
  compare(b) {
    return (0, $14e0f24ef4ac5c92$export$68781ddf31c0090f)(this, b);
  }
  constructor(...args) {
    (0, _class_private_field_init)(this, $35ea8db9cb2ccb90$var$_type, {
      writable: true,
      value: void 0
    });
    let [calendar, era, year, month, day2] = $35ea8db9cb2ccb90$var$shiftArgs(args);
    this.calendar = calendar;
    this.era = era;
    this.year = year;
    this.month = month;
    this.day = day2;
    (0, $735220c2d4774dd3$export$c4e2ecac49351ef2)(this);
  }
};
var $35ea8db9cb2ccb90$var$_type2 = /* @__PURE__ */ new WeakMap();
var $35ea8db9cb2ccb90$export$ca871e8dbb80966f = class _$35ea8db9cb2ccb90$export$ca871e8dbb80966f {
  /** Returns a copy of this date. */
  copy() {
    if (this.era) return new _$35ea8db9cb2ccb90$export$ca871e8dbb80966f(this.calendar, this.era, this.year, this.month, this.day, this.hour, this.minute, this.second, this.millisecond);
    else return new _$35ea8db9cb2ccb90$export$ca871e8dbb80966f(this.calendar, this.year, this.month, this.day, this.hour, this.minute, this.second, this.millisecond);
  }
  /** Returns a new `CalendarDateTime` with the given duration added to it. */
  add(duration2) {
    return (0, $735220c2d4774dd3$export$e16d8520af44a096)(this, duration2);
  }
  /** Returns a new `CalendarDateTime` with the given duration subtracted from it. */
  subtract(duration2) {
    return (0, $735220c2d4774dd3$export$4e2d2ead65e5f7e3)(this, duration2);
  }
  /** Returns a new `CalendarDateTime` with the given fields set to the provided values. Other fields will be constrained accordingly. */
  set(fields) {
    return (0, $735220c2d4774dd3$export$adaa4cf7ef1b65be)((0, $735220c2d4774dd3$export$e5d5e1c1822b6e56)(this, fields), fields);
  }
  /**
  * Returns a new `CalendarDateTime` with the given field adjusted by a specified amount.
  * When the resulting value reaches the limits of the field, it wraps around.
  */
  cycle(field, amount, options) {
    switch (field) {
      case "era":
      case "year":
      case "month":
      case "day":
        return (0, $735220c2d4774dd3$export$d52ced6badfb9a4c)(this, field, amount, options);
      default:
        return (0, $735220c2d4774dd3$export$dd02b3e0007dfe28)(this, field, amount, options);
    }
  }
  /** Converts the date to a native JavaScript Date object in the given time zone. */
  toDate(timeZone, disambiguation) {
    return (0, $11d87f3f76e88657$export$e67a095c620b86fe)(this, timeZone, disambiguation);
  }
  /** Converts the date to an ISO 8601 formatted string. */
  toString() {
    return (0, $fae977aafc393c5c$export$4223de14708adc63)(this);
  }
  /** Compares this date with another. A negative result indicates that this date is before the given one, and a positive date indicates that it is after. */
  compare(b) {
    let res = (0, $14e0f24ef4ac5c92$export$68781ddf31c0090f)(this, b);
    if (res === 0) return (0, $14e0f24ef4ac5c92$export$c19a80a9721b80f6)(this, (0, $11d87f3f76e88657$export$b21e0b124e224484)(b));
    return res;
  }
  constructor(...args) {
    (0, _class_private_field_init)(this, $35ea8db9cb2ccb90$var$_type2, {
      writable: true,
      value: void 0
    });
    let [calendar, era, year, month, day2] = $35ea8db9cb2ccb90$var$shiftArgs(args);
    this.calendar = calendar;
    this.era = era;
    this.year = year;
    this.month = month;
    this.day = day2;
    this.hour = args.shift() || 0;
    this.minute = args.shift() || 0;
    this.second = args.shift() || 0;
    this.millisecond = args.shift() || 0;
    (0, $735220c2d4774dd3$export$c4e2ecac49351ef2)(this);
  }
};
var $35ea8db9cb2ccb90$var$_type3 = /* @__PURE__ */ new WeakMap();
var $35ea8db9cb2ccb90$export$d3b7288e7994edea = class _$35ea8db9cb2ccb90$export$d3b7288e7994edea {
  /** Returns a copy of this date. */
  copy() {
    if (this.era) return new _$35ea8db9cb2ccb90$export$d3b7288e7994edea(this.calendar, this.era, this.year, this.month, this.day, this.timeZone, this.offset, this.hour, this.minute, this.second, this.millisecond);
    else return new _$35ea8db9cb2ccb90$export$d3b7288e7994edea(this.calendar, this.year, this.month, this.day, this.timeZone, this.offset, this.hour, this.minute, this.second, this.millisecond);
  }
  /** Returns a new `ZonedDateTime` with the given duration added to it. */
  add(duration2) {
    return (0, $735220c2d4774dd3$export$96b1d28349274637)(this, duration2);
  }
  /** Returns a new `ZonedDateTime` with the given duration subtracted from it. */
  subtract(duration2) {
    return (0, $735220c2d4774dd3$export$6814caac34ca03c7)(this, duration2);
  }
  /** Returns a new `ZonedDateTime` with the given fields set to the provided values. Other fields will be constrained accordingly. */
  set(fields, disambiguation) {
    return (0, $735220c2d4774dd3$export$31b5430eb18be4f8)(this, fields, disambiguation);
  }
  /**
  * Returns a new `ZonedDateTime` with the given field adjusted by a specified amount.
  * When the resulting value reaches the limits of the field, it wraps around.
  */
  cycle(field, amount, options) {
    return (0, $735220c2d4774dd3$export$9a297d111fc86b79)(this, field, amount, options);
  }
  /** Converts the date to a native JavaScript Date object. */
  toDate() {
    return (0, $11d87f3f76e88657$export$83aac07b4c37b25)(this);
  }
  /** Converts the date to an ISO 8601 formatted string, including the UTC offset and time zone identifier. */
  toString() {
    return (0, $fae977aafc393c5c$export$bf79f1ebf4b18792)(this);
  }
  /** Converts the date to an ISO 8601 formatted string in UTC. */
  toAbsoluteString() {
    return this.toDate().toISOString();
  }
  /** Compares this date with another. A negative result indicates that this date is before the given one, and a positive date indicates that it is after. */
  compare(b) {
    return this.toDate().getTime() - (0, $11d87f3f76e88657$export$84c95a83c799e074)(b, this.timeZone).toDate().getTime();
  }
  constructor(...args) {
    (0, _class_private_field_init)(this, $35ea8db9cb2ccb90$var$_type3, {
      writable: true,
      value: void 0
    });
    let [calendar, era, year, month, day2] = $35ea8db9cb2ccb90$var$shiftArgs(args);
    let timeZone = args.shift();
    let offset = args.shift();
    this.calendar = calendar;
    this.era = era;
    this.year = year;
    this.month = month;
    this.day = day2;
    this.timeZone = timeZone;
    this.offset = offset;
    this.hour = args.shift() || 0;
    this.minute = args.shift() || 0;
    this.second = args.shift() || 0;
    this.millisecond = args.shift() || 0;
    (0, $735220c2d4774dd3$export$c4e2ecac49351ef2)(this);
  }
};

// ../../carbon-org/carbon/packages/planning/src/scheduling/date-utils.ts
var SECOND_MS = 1e3;
var MINUTE_MS = 60 * SECOND_MS;
var HOUR_MS = 60 * MINUTE_MS;
var DAY_MS = 24 * HOUR_MS;
function toIsoDate(value) {
  if (value === null || value === void 0) return null;
  if (typeof value === "string") return value.slice(0, 10);
  const d = value;
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const day2 = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${month}-${day2}`;
}
function businessDay(instant, timeZone) {
  return $11d87f3f76e88657$export$93522d1a439f3617($fae977aafc393c5c$export$5adfdab05168c219(instant, timeZone)).toString();
}
function businessDayFromMs(ms, timeZone) {
  return localDayOf(ms, timeZone).dateKey;
}
var UNBROKEN_DAYS_FROM = Date.UTC(2011, 0, 1);
var localDays = /* @__PURE__ */ new Map();
function localDayOf(ms, timeZone) {
  const utcDay = Math.floor(ms / DAY_MS);
  let zone = localDays.get(timeZone);
  const known = zone?.get(utcDay);
  if (known) {
    for (const day3 of known) if (day3.start <= ms && ms < day3.end) return day3;
  }
  const date = $11d87f3f76e88657$export$93522d1a439f3617($11d87f3f76e88657$export$1b96692a1ba042ac(ms, timeZone));
  const day2 = {
    dateKey: date.toString(),
    weekday: $14e0f24ef4ac5c92$export$2061056d06d7cdf7(date, "en-US"),
    start: date.toDate(timeZone).getTime(),
    end: date.add({ days: 1 }).toDate(timeZone).getTime()
  };
  if (day2.start >= UNBROKEN_DAYS_FROM) {
    if (!zone) {
      zone = /* @__PURE__ */ new Map();
      localDays.set(timeZone, zone);
    }
    if (known) known.push(day2);
    else zone.set(utcDay, [day2]);
  }
  return day2;
}
function toInstantMs(value) {
  return value instanceof Date ? value.getTime() : Date.parse(value);
}
function msToInstantIso(ms) {
  return $11d87f3f76e88657$export$1b96692a1ba042ac(ms, "UTC").toAbsoluteString();
}

// ../../carbon-org/carbon/packages/planning/src/simulator/clock.ts
var MAX_DAYS = 400;
function plantTime(ms, timeZone) {
  const local = $11d87f3f76e88657$export$1b96692a1ba042ac(ms, timeZone);
  const two = (n) => String(n).padStart(2, "0");
  return {
    day: localDayOf(ms, timeZone).dateKey,
    time: `${two(local.hour)}:${two(local.minute)}`
  };
}
function plantDays(from, to, timeZone) {
  const days = [];
  let cursor = from;
  while (cursor < to && days.length < MAX_DAYS) {
    const day2 = localDayOf(cursor, timeZone);
    days.push(day2);
    cursor = Math.max(day2.end, cursor + 1);
  }
  return days;
}

// ../../carbon-org/carbon/packages/database/src/mrp-netting-sequence.ts
function trueSurplusByPeriod(onHand, demandByPeriod) {
  const balances = [];
  let balance = onHand;
  for (const demand of demandByPeriod) {
    balance -= demand;
    balances.push(balance);
  }
  const surplus = new Array(balances.length);
  let lowest = Number.POSITIVE_INFINITY;
  for (let t = balances.length - 1; t >= 0; t--) {
    lowest = Math.min(lowest, balances[t]);
    surplus[t] = Math.max(0, lowest);
  }
  return surplus;
}
function allocateCommonSurplus({
  surplusByPeriod,
  needs
}) {
  const surplus = [...surplusByPeriod];
  const ordered = [...needs].sort(
    (a, b) => a.periodIndex - b.periodIndex || (a.segmentId < b.segmentId ? -1 : a.segmentId > b.segmentId ? 1 : 0)
  );
  const draws = [];
  const remaining = [];
  for (const need of ordered) {
    const available = Math.max(0, surplus[need.periodIndex] ?? 0);
    const take = Math.min(Math.max(0, need.quantity), available);
    if (take > 0) {
      draws.push({ ...need, quantity: take });
      const left = available - take;
      for (let t = 0; t < surplus.length; t++) {
        surplus[t] = t >= need.periodIndex ? Math.max(0, surplus[t] - take) : Math.min(surplus[t], left);
      }
    }
    if (need.quantity - take > 0) {
      remaining.push({ ...need, quantity: need.quantity - take });
    }
  }
  return { draws, remaining };
}

// ../../carbon-org/carbon/packages/database/src/precision.ts
var SCALE = 5;
var RoundingMode = {
  /** Ties away from zero — matches Postgres round(). (Math.round(-2.5) = -2; Postgres = -3.) */
  HalfUp: "halfUp",
  /** Away from zero to the next step — scrap allowances. */
  Up: "up",
  Down: "down"
};
var shift = (value, exp) => {
  const [m, e = "0"] = value.toExponential().split("e");
  return Number(`${m}e${Number(e) + exp}`);
};
function round(value, scale = SCALE, mode = RoundingMode.HalfUp) {
  if (!Number.isFinite(value)) return value;
  const fn = mode === RoundingMode.Up ? (n) => Math.sign(n) * Math.ceil(Math.abs(n)) : mode === RoundingMode.Down ? (n) => Math.sign(n) * Math.floor(Math.abs(n)) : (n) => Math.sign(n) * Math.round(Math.abs(n));
  return shift(fn(shift(value, scale)), -scale);
}
function scrapAllowance(target, rate) {
  return round(target * rate, 0, RoundingMode.Up);
}

// ../../carbon-org/carbon/packages/database/src/supersession-pick.ts
var REDIRECTING_MODES = /* @__PURE__ */ new Set([
  "Consume First",
  "Prefer New",
  "Stock Only"
]);
function buildSupersessionRedirectMap(supersessions, asOfDate) {
  const byItem = /* @__PURE__ */ new Map();
  for (const s of supersessions) {
    byItem.set(s.itemId, s);
  }
  const redirect = /* @__PURE__ */ new Map();
  for (const [oldItemId, sup] of byItem) {
    if (!sup.successorItemId) continue;
    if (!REDIRECTING_MODES.has(sup.supersessionMode)) continue;
    const effective = !sup.successorEffectivityDate || sup.successorEffectivityDate <= asOfDate;
    if (!effective) continue;
    redirect.set(oldItemId, {
      to: sup.successorItemId,
      factor: Number(sup.conversionFactor ?? 1) || 1
    });
  }
  const collapsed = /* @__PURE__ */ new Map();
  for (const [oldId, start] of redirect) {
    let to = start.to;
    let factor = start.factor;
    const seen = /* @__PURE__ */ new Set([oldId]);
    while (redirect.has(to) && !seen.has(to)) {
      seen.add(to);
      const next = redirect.get(to);
      factor *= next.factor;
      to = next.to;
    }
    if (!redirect.has(to)) collapsed.set(oldId, { to, factor });
  }
  return collapsed;
}
function consumableInWholeAssemblies(onHand, perAssembly) {
  const stock = Math.max(0, Number(onHand) || 0);
  const per = Number(perAssembly) || 0;
  if (per <= 0) return stock;
  const assemblies = round(round(stock / per), 0, RoundingMode.Down);
  return round(assemblies * per);
}
function buildConsumeFirstHops(supersessions, asOfDate) {
  const byItem = /* @__PURE__ */ new Map();
  for (const s of supersessions) byItem.set(s.itemId, s);
  const effective = (s) => !!s && !!s.successorItemId && REDIRECTING_MODES.has(s.supersessionMode) && (!s.successorEffectivityDate || s.successorEffectivityDate <= asOfDate);
  const chainTerminates = (oldId) => {
    const walked = /* @__PURE__ */ new Set([oldId]);
    let current = byItem.get(oldId).successorItemId;
    while (effective(byItem.get(current))) {
      if (walked.has(current)) return false;
      walked.add(current);
      current = byItem.get(current).successorItemId;
    }
    return true;
  };
  const hops = /* @__PURE__ */ new Map();
  for (const [oldId, start] of byItem) {
    if (start.supersessionMode !== "Consume First" || !effective(start)) {
      continue;
    }
    if (!chainTerminates(oldId)) continue;
    let to = start.successorItemId;
    let factor = Number(start.conversionFactor ?? 1) || 1;
    const seen = /* @__PURE__ */ new Set([oldId]);
    let next = byItem.get(to);
    while (effective(next) && next.supersessionMode !== "Consume First" && !seen.has(to)) {
      seen.add(to);
      factor *= Number(next.conversionFactor ?? 1) || 1;
      to = next.successorItemId;
      next = byItem.get(to);
    }
    hops.set(oldId, { to, factor });
  }
  return hops;
}

// ../../carbon-org/carbon/packages/database/src/mrp-engine.ts
var KEY_SEP = "";
var COMMON_SEGMENT = "";
function makeKey(locationId2, periodId, itemId, segmentId = COMMON_SEGMENT) {
  return locationId2 + KEY_SEP + periodId + KEY_SEP + itemId + KEY_SEP + segmentId;
}
function splitKey(key) {
  const parts = key.split(KEY_SEP);
  return [parts[0], parts[1], parts[2], parts[3] ?? COMMON_SEGMENT];
}
function makeLocationItemKey(locationId2, itemId, segmentId = COMMON_SEGMENT) {
  return locationId2 + KEY_SEP + itemId + KEY_SEP + segmentId;
}
function splitLocationItemKey(key) {
  const parts = key.split(KEY_SEP);
  return [parts[0], parts[1], parts[2] ?? COMMON_SEGMENT];
}
function makeActualKey(itemId, locationId2, periodId, sourceType, segmentId = COMMON_SEGMENT) {
  return itemId + KEY_SEP + locationId2 + KEY_SEP + periodId + KEY_SEP + sourceType + KEY_SEP + segmentId;
}
function splitActualKey(key) {
  const parts = key.split(KEY_SEP);
  return [
    parts[0],
    parts[1],
    parts[2],
    parts[3],
    parts[4] ?? COMMON_SEGMENT
  ];
}
function effectiveReplenishment(repSys) {
  return repSys === "Buy and Make" ? "Buy" : repSys;
}
function isInlineProduction(child, childReplenishment) {
  return child.methodType === "Make to Order" && effectiveReplenishment(childReplenishment) === "Make";
}
function childDemand(child, parentQuantity, scrapRateByItem, inline) {
  const target = child.quantity * parentQuantity;
  return scrapRateByItem && !inline ? target + scrapAllowance(target, scrapRateByItem.get(child.itemId) ?? 0) : target;
}
function computeLowLevelCodes(bomByItem) {
  const indegree = /* @__PURE__ */ new Map();
  const nodes = /* @__PURE__ */ new Set();
  for (const [parent, children] of bomByItem) {
    nodes.add(parent);
    if (!indegree.has(parent)) indegree.set(parent, 0);
    for (const child of children) {
      nodes.add(child.itemId);
      indegree.set(child.itemId, (indegree.get(child.itemId) ?? 0) + 1);
    }
  }
  const llc = /* @__PURE__ */ new Map();
  const queue = [];
  for (const n of nodes) {
    if ((indegree.get(n) ?? 0) === 0) {
      llc.set(n, 0);
      queue.push(n);
    }
  }
  let head = 0;
  while (head < queue.length) {
    const item = queue[head++];
    const level = llc.get(item) ?? 0;
    for (const child of bomByItem.get(item) ?? []) {
      const next = level + 1;
      if (next > (llc.get(child.itemId) ?? -1)) llc.set(child.itemId, next);
      const remaining = (indegree.get(child.itemId) ?? 0) - 1;
      indegree.set(child.itemId, remaining);
      if (remaining === 0) queue.push(child.itemId);
    }
  }
  const cycleItemIds = /* @__PURE__ */ new Set();
  if (queue.length < nodes.size) {
    for (const n of nodes) {
      if (!llc.has(n) || (indegree.get(n) ?? 0) > 0) cycleItemIds.add(n);
    }
  }
  return { llc, cycleItemIds };
}
function explodeBom(input) {
  const {
    bomByItem,
    replenishmentSystemByItem,
    leadTimeByItem,
    periods,
    topLevelContributors
  } = input;
  const grossDemand = new Map(input.grossDemand);
  const onHandByLocationItem = new Map(input.onHandByLocationItem);
  const jobSupply = input.jobSupplyByLocationPeriodItem;
  const bomDerivedDemand = /* @__PURE__ */ new Map();
  const demandContributors = /* @__PURE__ */ new Map();
  const consumeFirstRedirect = input.consumeFirstRedirect ?? /* @__PURE__ */ new Map();
  const segmentBomByItem = input.segmentBomByItem;
  const commonSurplusBlocked = input.commonSurplusBlocked ?? /* @__PURE__ */ new Set();
  const demandExcluded = input.demandExcluded ?? /* @__PURE__ */ new Set();
  const horizonPeriods = input.horizonPeriods ?? periods.length;
  const commonSurplusDraws = /* @__PURE__ */ new Map();
  const groupSegments = input.groupSegments ?? /* @__PURE__ */ new Set();
  const { planSupply, scrapRateByItem } = input;
  const withSegmentEdges = (() => {
    if (!segmentBomByItem) return bomByItem;
    const withEdges = new Map(bomByItem);
    for (const [parent, children] of segmentBomByItem) {
      withEdges.set(parent, [...withEdges.get(parent) ?? [], ...children]);
    }
    return withEdges;
  })();
  const levelingBom = consumeFirstRedirect.size === 0 ? withSegmentEdges : (() => {
    const withEdges = new Map(withSegmentEdges);
    for (const [oldItemId, { to }] of consumeFirstRedirect) {
      withEdges.set(oldItemId, [
        ...withEdges.get(oldItemId) ?? [],
        { itemId: to, quantity: 0, methodType: "Pull from Inventory" }
      ]);
    }
    return withEdges;
  })();
  const { llc, cycleItemIds } = computeLowLevelCodes(levelingBom);
  const withoutCycles = (bom) => cycleItemIds.size > 0 ? new Map([...bom].filter(([itemId]) => !cycleItemIds.has(itemId))) : bom;
  const explodableBom = withoutCycles(bomByItem);
  const explodableSegmentBom = segmentBomByItem ? withoutCycles(segmentBomByItem) : explodableBom;
  const maxCleanLevel = llc.size > 0 ? Math.max(...llc.values()) : 0;
  const cycleLevel = cycleItemIds.size > 0 ? maxCleanLevel + 1 : maxCleanLevel;
  for (const itemId of cycleItemIds) {
    llc.set(itemId, cycleLevel);
  }
  const maxLevel = cycleLevel;
  const periodIndexById = new Map(periods.map((p, i) => [p.id, i]));
  const netAndExplode = (locationId2, itemId, segmentId, draws) => {
    const isCommon = segmentId === COMMON_SEGMENT;
    const explodable = isCommon ? explodableBom : explodableSegmentBom;
    const effRepSys = effectiveReplenishment(
      replenishmentSystemByItem.get(itemId)
    );
    const invKey = makeLocationItemKey(locationId2, itemId, segmentId);
    const excluded = isCommon && demandExcluded.has(invKey);
    const grossAt = (periodKey) => grossDemand.get(periodKey) ?? 0;
    let running = onHandByLocationItem.get(invKey) ?? 0;
    const planned = planSupply && isCommon && !consumeFirstRedirect.has(itemId) ? planSupply({
      locationId: locationId2,
      itemId,
      segmentId,
      grossByPeriod: periods.map(
        (period) => excluded ? 0 : grossAt(makeKey(locationId2, period.id, itemId, segmentId))
      ),
      supplyByPeriod: periods.map(
        (period) => jobSupply.get(
          makeKey(locationId2, period.id, itemId, segmentId)
        ) ?? 0
      ),
      onHand: running,
      lowLevelCode: llc.get(itemId) ?? 0
    }) : null;
    const grossOf = (periodKey) => excluded && planned ? 0 : grossAt(periodKey);
    for (const [index, period] of periods.entries()) {
      const periodKey = makeKey(locationId2, period.id, itemId, segmentId);
      running += jobSupply.get(periodKey) ?? 0;
      running += draws?.get(index) ?? 0;
      const grossQty = grossOf(periodKey);
      if (grossQty <= 0) continue;
      const redirect = isCommon ? consumeFirstRedirect.get(itemId) : void 0;
      if (redirect) {
        running = redirectConsumeFirstShortfall({
          itemId,
          periodKey,
          successorKey: makeKey(locationId2, period.id, redirect.to, segmentId),
          factor: redirect.factor,
          grossQty,
          running,
          successorIsMake: effectiveReplenishment(
            replenishmentSystemByItem.get(redirect.to)
          ) === "Make",
          bomByItem,
          grossDemand,
          bomDerivedDemand,
          demandContributors
        });
        continue;
      }
      const netRequirement = Math.max(0, grossQty - Math.max(0, running));
      running = Math.max(0, running - grossQty);
      if (planned || netRequirement <= 0 || effRepSys !== "Make") continue;
      const explosionQty = scrapRateByItem ? netRequirement + scrapAllowance(netRequirement, scrapRateByItem.get(itemId) ?? 0) : netRequirement;
      const parentLeadTimeWeeks = round(
        (leadTimeByItem.get(itemId) ?? 7) / 7,
        0,
        RoundingMode.Up
      );
      const targetPeriod = periods[Math.max(
        0,
        (periodIndexById.get(period.id) ?? 0) - parentLeadTimeWeeks
      )];
      if (!targetPeriod) continue;
      const children = explodable.get(itemId) ?? [];
      for (const child of children) {
        const inline = isInlineProduction(
          child,
          replenishmentSystemByItem.get(child.itemId)
        );
        const childQty = childDemand(
          child,
          explosionQty,
          scrapRateByItem,
          inline
        );
        const childKey = makeKey(
          locationId2,
          targetPeriod.id,
          child.itemId,
          segmentId
        );
        grossDemand.set(childKey, (grossDemand.get(childKey) ?? 0) + childQty);
        if (!inline) {
          bomDerivedDemand.set(
            childKey,
            (bomDerivedDemand.get(childKey) ?? 0) + childQty
          );
        }
        const parentContributors = [
          ...demandContributors.get(periodKey) ?? [],
          ...topLevelContributors.get(periodKey) ?? []
        ];
        if (parentContributors.length > 0) {
          const childContributors = demandContributors.get(childKey) ?? [];
          const netShare = groupSegments.has(segmentId) ? netRequirement / grossQty : 1;
          for (const pc of parentContributors) {
            childContributors.push({
              ...pc,
              quantity: pc.quantity * netShare * child.quantity,
              // A substituted child carries the old part it replaced so the
              // demand can be shown as "redirected from <old part>".
              redirectedFromItemId: child.redirectedFromItemId ?? pc.redirectedFromItemId,
              perAssemblyQuantity: child.quantity
            });
          }
          demandContributors.set(childKey, childContributors);
        }
      }
    }
    if (planned && effRepSys === "Make") {
      explodePlannedOrders(locationId2, itemId, segmentId, planned, explodable);
    }
    onHandByLocationItem.set(invKey, running);
  };
  const clampPeriodIndex = (index) => Math.max(0, Math.min(periods.length - 1, index));
  const explodePlannedOrders = (locationId2, itemId, segmentId, planned, explodable) => {
    const inheritedContributorPeriods = /* @__PURE__ */ new Set();
    for (const explosion of planned.explosions) {
      if (explosion.quantity <= 0) continue;
      const releasePeriod = periods[clampPeriodIndex(explosion.releasePeriodIndex)];
      const contributorPeriod = periods[clampPeriodIndex(explosion.contributorPeriodIndex)];
      if (!releasePeriod || !contributorPeriod) continue;
      const contributorKey = makeKey(
        locationId2,
        contributorPeriod.id,
        itemId,
        segmentId
      );
      for (const [line, child] of (explodable.get(itemId) ?? []).entries()) {
        const inline = isInlineProduction(
          child,
          replenishmentSystemByItem.get(child.itemId)
        );
        const childQty = childDemand(
          child,
          explosion.quantity,
          scrapRateByItem,
          inline
        );
        const childKey = makeKey(
          locationId2,
          releasePeriod.id,
          child.itemId,
          segmentId
        );
        grossDemand.set(childKey, (grossDemand.get(childKey) ?? 0) + childQty);
        if (!inline) {
          bomDerivedDemand.set(
            childKey,
            (bomDerivedDemand.get(childKey) ?? 0) + childQty
          );
        }
        const inheritKey = `${contributorPeriod.id}${KEY_SEP}${line}`;
        if (inheritedContributorPeriods.has(inheritKey)) continue;
        inheritedContributorPeriods.add(inheritKey);
        const parentContributors = [
          ...demandContributors.get(contributorKey) ?? [],
          ...topLevelContributors.get(contributorKey) ?? []
        ];
        if (parentContributors.length === 0) continue;
        const childContributors = demandContributors.get(childKey) ?? [];
        for (const pc of parentContributors) {
          childContributors.push({
            ...pc,
            quantity: pc.quantity * child.quantity,
            redirectedFromItemId: child.redirectedFromItemId ?? pc.redirectedFromItemId,
            perAssemblyQuantity: child.quantity
          });
        }
        demandContributors.set(childKey, childContributors);
      }
    }
  };
  const segmentNeeds = (locationId2, itemId, segmentId) => {
    const needs = [];
    let running = onHandByLocationItem.get(
      makeLocationItemKey(locationId2, itemId, segmentId)
    ) ?? 0;
    for (const [index, period] of periods.entries()) {
      const periodKey = makeKey(locationId2, period.id, itemId, segmentId);
      running += jobSupply.get(periodKey) ?? 0;
      const grossQty = grossDemand.get(periodKey) ?? 0;
      if (grossQty <= 0) continue;
      const need = Math.max(0, grossQty - Math.max(0, running));
      running = Math.max(0, running - grossQty);
      if (need > 0)
        needs.push({ segmentId, periodIndex: index, quantity: need });
    }
    return needs;
  };
  for (let level = 0; level <= maxLevel; level++) {
    const locItemsAtLevel = /* @__PURE__ */ new Set();
    for (const [key, qty] of grossDemand) {
      if (qty <= 0) continue;
      const [locationId2, , itemId, segmentId] = splitKey(key);
      if ((llc.get(itemId) ?? 0) === level) {
        locItemsAtLevel.add(makeLocationItemKey(locationId2, itemId, segmentId));
      }
    }
    for (const locItem of input.extraPlanningKeys ?? []) {
      const [, itemId, segmentId] = splitLocationItemKey(locItem);
      if (segmentId !== COMMON_SEGMENT) continue;
      if ((llc.get(itemId) ?? 0) === level) locItemsAtLevel.add(locItem);
    }
    const segmentsByLocationItem = /* @__PURE__ */ new Map();
    for (const locItem of locItemsAtLevel) {
      const [locationId2, itemId, segmentId] = splitLocationItemKey(locItem);
      if (segmentId === COMMON_SEGMENT) {
        netAndExplode(locationId2, itemId, segmentId);
        continue;
      }
      const commonKey = makeLocationItemKey(locationId2, itemId);
      const segments = segmentsByLocationItem.get(commonKey) ?? [];
      segments.push(segmentId);
      segmentsByLocationItem.set(commonKey, segments);
    }
    for (const [commonKey, segments] of segmentsByLocationItem) {
      segments.sort();
      const [locationId2, itemId] = splitLocationItemKey(commonKey);
      const drawsBySegment = /* @__PURE__ */ new Map();
      if (!commonSurplusBlocked.has(commonKey)) {
        const needs = segments.flatMap(
          (segmentId) => segmentNeeds(locationId2, itemId, segmentId)
        );
        const commonOnHand = input.onHandByLocationItem.get(commonKey) ?? 0;
        if (needs.length > 0 && commonOnHand > 0) {
          const commonDemand = periods.map(
            (period) => grossDemand.get(makeKey(locationId2, period.id, itemId)) ?? 0
          );
          const { draws } = allocateCommonSurplus({
            surplusByPeriod: surplusWithinHorizon(
              commonOnHand,
              commonDemand,
              horizonPeriods
            ),
            needs
          });
          for (const draw of draws) {
            const period = periods[draw.periodIndex];
            if (!period) continue;
            const bySegment = drawsBySegment.get(draw.segmentId) ?? /* @__PURE__ */ new Map();
            bySegment.set(
              draw.periodIndex,
              (bySegment.get(draw.periodIndex) ?? 0) + draw.quantity
            );
            drawsBySegment.set(draw.segmentId, bySegment);
            const drawKey = makeKey(
              locationId2,
              period.id,
              itemId,
              draw.segmentId
            );
            commonSurplusDraws.set(
              drawKey,
              (commonSurplusDraws.get(drawKey) ?? 0) + draw.quantity
            );
          }
        }
      }
      for (const segmentId of segments) {
        netAndExplode(
          locationId2,
          itemId,
          segmentId,
          drawsBySegment.get(segmentId)
        );
      }
    }
  }
  return {
    grossDemand,
    bomDerivedDemand,
    demandContributors,
    cycleItemIds,
    commonSurplusDraws
  };
}
function surplusWithinHorizon(onHand, demandByPeriod, horizonPeriods) {
  if (horizonPeriods >= demandByPeriod.length) {
    return trueSurplusByPeriod(onHand, demandByPeriod);
  }
  return demandByPeriod.map(
    (_, t) => trueSurplusByPeriod(onHand, demandByPeriod.slice(0, t + horizonPeriods))[t] ?? 0
  );
}
function netConsumeFirstContributors(args) {
  const { itemId, contributors, grossQty, factor, perAssemblyOf } = args;
  let running = Math.max(0, args.running);
  const kept = [];
  const moved = [];
  let attributed = 0;
  let consumed = 0;
  for (const c of contributors) {
    const share = Math.min(c.quantity, Math.max(0, grossQty - attributed));
    const take = Math.min(
      share,
      consumableInWholeAssemblies(running, perAssemblyOf(c))
    );
    running -= take;
    attributed += share;
    consumed += take;
    if (take > 0) kept.push({ ...c, quantity: take });
    if (share - take > 0) {
      moved.push({
        ...c,
        quantity: (share - take) * factor,
        redirectedFromItemId: c.redirectedFromItemId ?? itemId,
        perAssemblyQuantity: c.perAssemblyQuantity == null ? void 0 : c.perAssemblyQuantity * factor
      });
    }
  }
  const unattributed = Math.max(0, grossQty - attributed);
  const unitTake = Math.min(running, unattributed);
  running -= unitTake;
  consumed += unitTake;
  return { kept, moved, consumed, running };
}
function redirectConsumeFirstShortfall(args) {
  const {
    itemId,
    periodKey,
    successorKey,
    factor,
    grossQty,
    successorIsMake,
    bomByItem,
    grossDemand,
    bomDerivedDemand,
    demandContributors
  } = args;
  const contributors = demandContributors.get(periodKey) ?? [];
  const { kept, moved, consumed, running } = netConsumeFirstContributors({
    itemId,
    contributors,
    grossQty,
    running: args.running,
    factor,
    perAssemblyOf: (c) => c.perAssemblyQuantity ?? bomByItem.get(c.parentItemId)?.find((child) => child.itemId === itemId)?.quantity ?? 0
  });
  const shortfall = grossQty - consumed;
  if (shortfall <= 0) return running;
  const keptShare = consumed / grossQty;
  const derivedOld = bomDerivedDemand.get(periodKey) ?? 0;
  const keptDerived = derivedOld * keptShare;
  if (keptDerived > 0) {
    bomDerivedDemand.set(periodKey, keptDerived);
  } else {
    bomDerivedDemand.delete(periodKey);
  }
  grossDemand.set(
    successorKey,
    (grossDemand.get(successorKey) ?? 0) + shortfall * factor
  );
  const movedDerived = successorIsMake ? (derivedOld - keptDerived) * factor : shortfall * factor;
  if (movedDerived > 0) {
    bomDerivedDemand.set(
      successorKey,
      (bomDerivedDemand.get(successorKey) ?? 0) + movedDerived
    );
  }
  if (contributors.length > 0) {
    if (kept.length > 0) {
      demandContributors.set(periodKey, kept);
    } else {
      demandContributors.delete(periodKey);
    }
    demandContributors.set(
      successorKey,
      (demandContributors.get(successorKey) ?? []).concat(moved)
    );
  }
  return running;
}

// ../../carbon-org/carbon/packages/utils/src/planning-sizing.ts
var FORECAST_IGNORING_POLICIES = [
  "Fixed Reorder Quantity",
  "Maximum Quantity"
];
function planDemandForecast(reorderingPolicy) {
  return !FORECAST_IGNORING_POLICIES.includes(
    reorderingPolicy
  );
}
var ceilToMultiple = (value, multiple) => round(value / multiple, 0, RoundingMode.Up) * multiple;
var ceilUnits = (value) => round(value, 0, RoundingMode.Up);
var intFloorDiv = (a, b) => (a - a % b) / b;
var DAYS_IN_PERIOD = 7;
var WORKING_DAYS_IN_PERIOD = 5;
var MAX_ORDERS_PER_PERIOD = 1e4;
function lotSizeBatches(quantity, lotSize) {
  if (!(lotSize > 0) || quantity <= lotSize) {
    return [{ quantity, dayOffset: 0 }];
  }
  const numberOfBatches = ceilUnits(quantity / lotSize);
  return Array.from({ length: numberOfBatches }, (_, batch) => ({
    quantity: Math.min(lotSize, quantity - batch * lotSize),
    // integer floor — mirrors the original Math.floor without a raw-rounding call
    dayOffset: intFloorDiv(batch * DAYS_IN_PERIOD, numberOfBatches)
  }));
}
var floorToMultiple = (value, multiple) => round(value / multiple, 0, RoundingMode.Down) * multiple;
function demandBasedPerOrder(lotSize, maximumOrderQuantity, orderMultiple) {
  const limits = [lotSize, maximumOrderQuantity].filter((n) => n > 0);
  if (limits.length === 0) return 0;
  const limit = Math.min(...limits);
  if (orderMultiple > 0) {
    return Math.max(orderMultiple, floorToMultiple(limit, orderMultiple));
  }
  return limit;
}
function orderSizingRules(policyName, params) {
  const lotSize = Number(params.lotSize) || 0;
  const maximumOrderQuantity = Number(params.maximumOrderQuantity) || 0;
  const minimumOrderQuantity = Number(params.minimumOrderQuantity) || 0;
  const orderMultiple = Number(params.orderMultiple) || 0;
  switch (policyName) {
    case "Demand-Based Reorder": {
      const perOrder = demandBasedPerOrder(
        lotSize,
        maximumOrderQuantity,
        orderMultiple
      );
      return {
        perOrder,
        daily: false,
        maximum: perOrder,
        minimum: minimumOrderQuantity,
        multiples: [orderMultiple]
      };
    }
    case "Fixed Reorder Quantity": {
      const reorderQuantity = Number(params.reorderQuantity) || 0;
      const fixed = reorderQuantity > 0 ? reorderQuantity : Number(params.reorderPoint) || 0;
      return {
        perOrder: fixed,
        daily: true,
        maximum: fixed,
        minimum: 0,
        multiples: [fixed]
      };
    }
    case "Maximum Quantity":
      return {
        perOrder: maximumOrderQuantity,
        daily: true,
        maximum: maximumOrderQuantity,
        minimum: minimumOrderQuantity,
        // as computePlanningOrders: a multiple of 1 is no rule
        multiples: [orderMultiple > 1 ? orderMultiple : 0, lotSize]
      };
    default:
      return {
        perOrder: 0,
        daily: false,
        maximum: 0,
        minimum: 0,
        multiples: []
      };
  }
}
function reducedOrderQuantity(required, current, rules) {
  let quantity = Math.max(required, rules.minimum);
  for (const multiple of rules.multiples) {
    if (multiple > 0) quantity = ceilToMultiple(quantity, multiple);
  }
  return Math.min(quantity, current);
}
function computePlanningOrders(input) {
  const { reorderingPolicy, periods, projections, todayDate, params } = input;
  const {
    demandAccumulationPeriod,
    demandAccumulationSafetyStock,
    leadTime: leadTime2,
    lotSize,
    maximumInventoryQuantity,
    maximumOrderQuantity,
    minimumOrderQuantity,
    orderMultiple,
    reorderPoint,
    reorderQuantity
  } = params;
  const orders = [];
  if (reorderingPolicy === "Manual Reorder") return orders;
  const todaysDate = $fae977aafc393c5c$export$6b862160d295c8e(todayDate);
  let orderedQuantity = 0;
  switch (reorderingPolicy) {
    case "Demand-Based Reorder": {
      const windowLength = Math.max(
        1,
        round(Number(demandAccumulationPeriod) || 1, 0, RoundingMode.Down)
      );
      const batches = [];
      for (let i = 0; i < periods.length; i += windowLength) {
        const windowEnd = Math.min(i + windowLength, periods.length);
        let firstDipIndex = -1;
        let endOfWindowProjection = 0;
        for (let j = i; j < windowEnd; j++) {
          const periodProjection = projections[j] || 0;
          const effective = periodProjection + orderedQuantity;
          if (firstDipIndex === -1 && effective < demandAccumulationSafetyStock) {
            firstDipIndex = j;
          }
          endOfWindowProjection = effective;
        }
        if (endOfWindowProjection >= demandAccumulationSafetyStock) continue;
        if (firstDipIndex === -1) firstDipIndex = i;
        const currentPeriod = periods[firstDipIndex];
        if (!currentPeriod) continue;
        let totalOrderQuantity = Math.max(
          0,
          demandAccumulationSafetyStock - endOfWindowProjection
        );
        totalOrderQuantity = Math.max(totalOrderQuantity, minimumOrderQuantity);
        if (orderMultiple > 0) {
          totalOrderQuantity = ceilToMultiple(
            totalOrderQuantity,
            orderMultiple
          );
        }
        const perOrder = demandBasedPerOrder(
          lotSize,
          maximumOrderQuantity,
          orderMultiple
        );
        let neededPeriod = firstDipIndex;
        let orderedBefore = orderedQuantity;
        for (const batch of lotSizeBatches(totalOrderQuantity, perOrder)) {
          let j = neededPeriod;
          while (j < periods.length && (projections[j] || 0) + orderedBefore >= demandAccumulationSafetyStock) {
            j++;
          }
          if (j < periods.length) neededPeriod = j;
          batches.push({
            periodIndex: neededPeriod,
            quantity: batch.quantity,
            projectedStock: endOfWindowProjection
          });
          orderedBefore += batch.quantity;
        }
        orderedQuantity += totalOrderQuantity;
      }
      const batchesInWeek = /* @__PURE__ */ new Map();
      for (const batch of batches) {
        batchesInWeek.set(
          batch.periodIndex,
          (batchesInWeek.get(batch.periodIndex) ?? 0) + 1
        );
      }
      const placedInWeek = /* @__PURE__ */ new Map();
      for (const batch of batches) {
        const period = periods[batch.periodIndex];
        if (!period) continue;
        const indexInWeek = placedInWeek.get(batch.periodIndex) ?? 0;
        placedInWeek.set(batch.periodIndex, indexInWeek + 1);
        const dueDate = $fae977aafc393c5c$export$6b862160d295c8e(period.startDate).add({
          days: intFloorDiv(
            indexInWeek * DAYS_IN_PERIOD,
            batchesInWeek.get(batch.periodIndex) ?? 1
          )
        });
        const startDate = dueDate.subtract({ days: leadTime2 });
        orders.push({
          startDate: startDate.toString(),
          dueDate: dueDate.toString(),
          quantity: batch.quantity,
          periodId: period.id,
          isASAP: startDate.compare(todaysDate) < 0,
          policyName: "Demand-Based Reorder",
          triggerValues: {
            projectedStock: batch.projectedStock,
            safetyStock: demandAccumulationSafetyStock,
            lotSize,
            leadTime: leadTime2
          }
        });
      }
      return orders;
    }
    case "Fixed Reorder Quantity": {
      for (let i = 0; i < periods.length; i++) {
        const period = periods[i];
        if (!period) continue;
        const projectedQuantity = projections[i] || 0;
        let ordersInPeriod = 0;
        while (reorderPoint - (projectedQuantity + orderedQuantity) > 0 && ordersInPeriod < MAX_ORDERS_PER_PERIOD) {
          const orderQuantity = reorderQuantity > 0 ? reorderQuantity : reorderPoint;
          if (orderQuantity <= 0) break;
          const dueDate = $fae977aafc393c5c$export$6b862160d295c8e(period.startDate).add({
            days: ordersInPeriod % WORKING_DAYS_IN_PERIOD
          });
          const startDate = dueDate.subtract({ days: leadTime2 });
          orders.push({
            startDate: startDate.toString(),
            dueDate: dueDate.toString(),
            quantity: orderQuantity,
            periodId: period.id,
            isASAP: startDate.compare(todaysDate) < 0,
            policyName: "Fixed Reorder Quantity",
            triggerValues: {
              projectedStock: projectedQuantity + orderedQuantity,
              reorderPoint,
              reorderQuantity,
              leadTime: leadTime2
            }
          });
          ordersInPeriod++;
          orderedQuantity += orderQuantity;
        }
      }
      return orders;
    }
    case "Maximum Quantity": {
      for (let i = 0; i < periods.length; i++) {
        const period = periods[i];
        if (!period) continue;
        const projectedQuantity = projections[i] || 0;
        if (projectedQuantity + orderedQuantity >= reorderPoint) continue;
        const fillTo = Math.max(reorderPoint, maximumInventoryQuantity);
        let ordersInPeriod = 0;
        while (projectedQuantity + orderedQuantity < fillTo && ordersInPeriod < MAX_ORDERS_PER_PERIOD) {
          const dueDate = $fae977aafc393c5c$export$6b862160d295c8e(period.startDate).add({
            days: ordersInPeriod % WORKING_DAYS_IN_PERIOD
          });
          const startDate = dueDate.subtract({ days: leadTime2 });
          const requiredQuantity = fillTo - (projectedQuantity + orderedQuantity);
          let orderQuantity = Math.max(minimumOrderQuantity, requiredQuantity);
          if (orderQuantity <= 0) break;
          if (orderMultiple && orderMultiple > 1) {
            orderQuantity = ceilToMultiple(orderQuantity, orderMultiple);
          }
          if (lotSize > 0) {
            orderQuantity = ceilToMultiple(orderQuantity, lotSize);
          }
          if (maximumOrderQuantity > 0) {
            orderQuantity = Math.min(orderQuantity, maximumOrderQuantity);
          }
          orders.push({
            startDate: startDate.toString(),
            dueDate: dueDate.toString(),
            quantity: orderQuantity,
            periodId: period.id,
            isASAP: startDate.compare(todaysDate) < 0 && projectedQuantity + orderedQuantity < 0,
            policyName: "Maximum Quantity",
            triggerValues: {
              projectedStock: projectedQuantity + orderedQuantity,
              reorderPoint,
              leadTime: leadTime2,
              reorderQuantity
            }
          });
          ordersInPeriod++;
          orderedQuantity += orderQuantity;
        }
      }
      return orders;
    }
    default:
      return orders;
  }
}

// ../../carbon-org/carbon/packages/planning/src/mrp/row-sizing.ts
var DAYS_PER_PERIOD = 7;
function daysBetween(a, b) {
  return a === b ? 0 : $fae977aafc393c5c$export$6b862160d295c8e(a).compare($fae977aafc393c5c$export$6b862160d295c8e(b));
}
function addDays(dateIso, days) {
  return $fae977aafc393c5c$export$6b862160d295c8e(dateIso).add({ days }).toString();
}
function weekIndexOn(periods, dateIso) {
  let index = 0;
  for (const [i, period] of periods.entries()) {
    if (period.startDate <= dateIso) index = i;
    else break;
  }
  return index;
}
function weekIndexInHorizon(periods, dateIso) {
  const lastPeriod = periods[periods.length - 1];
  if (lastPeriod && daysBetween(dateIso, lastPeriod.startDate) >= DAYS_PER_PERIOD) {
    return null;
  }
  return weekIndexOn(periods, dateIso);
}
function earlierDate(a, b) {
  return a <= b ? a : b;
}
function laterDate(a, b) {
  return a >= b ? a : b;
}
function quantityAfterApply(order, quantity) {
  if (!order.purchaseOrderLineId) return quantity;
  const factor = order.conversionFactor && order.conversionFactor > 0 ? order.conversionFactor : 1;
  const purchaseUnits = round(round(quantity / factor), 0, RoundingMode.Up);
  return round(purchaseUnits * factor);
}
function supplyTarget(order) {
  return order.purchaseOrderLineId ?? order.jobId ?? order.plannedOrderId ?? null;
}
function isOrderFrozen(order, todayDate, leadTimeDays = 0) {
  if (order.plannedOrderId) return false;
  return daysBetween(order.dueDate, todayDate) < Math.max(leadTimeDays, 0);
}
function daysLate(order, firstNeed, todayDate) {
  return daysBetween(
    laterDate(order.dueDate, todayDate),
    laterDate(firstNeed.startDate, todayDate)
  );
}
function walkOrderCoverage(input) {
  const { onHand, demandPeriods, openOrders, periods, policyFloor } = input;
  const lastPeriod = periods[periods.length - 1];
  const isInsideHorizon = (order) => !lastPeriod || daysBetween(order.dueDate, lastPeriod.startDate) < DAYS_PER_PERIOD;
  const orders = openOrders.filter(isInsideHorizon).map((order) => ({
    order,
    consumed: 0,
    holdsFloor: false,
    firstNeed: null
  })).sort((a, b) => daysBetween(a.order.dueDate, b.order.dueDate));
  let balance = onHand;
  let cursor = 0;
  const cover = (need) => {
    while (balance < 0 && cursor < orders.length) {
      const state = orders[cursor];
      if (!state) break;
      const available = state.order.quantity - state.consumed;
      if (available <= 0) {
        cursor++;
        continue;
      }
      const take = Math.min(available, -balance);
      state.consumed += take;
      balance += take;
      if (!need) state.holdsFloor = true;
      else if (!state.firstNeed) state.firstNeed = need;
      if (state.consumed >= state.order.quantity) cursor++;
    }
  };
  balance -= Math.max(policyFloor, 0);
  cover(null);
  for (const demand of demandPeriods) {
    balance -= demand.quantity;
    cover({ periodId: demand.periodId, startDate: demand.startDate });
  }
  return orders;
}
function firstNeedPeriodByOrder(input, frozen) {
  const needs = /* @__PURE__ */ new Map();
  for (const { order, firstNeed } of walkOrderCoverage(input)) {
    const ref = supplyTarget(order);
    if (!ref || !firstNeed) continue;
    if (frozen && isOrderFrozen(order, frozen.todayDate, frozen.leadTimeDays) && daysLate(order, firstNeed, frozen.todayDate) > frozen.toleranceDays) {
      continue;
    }
    needs.set(ref, firstNeed.periodId);
  }
  return needs;
}
function deriveChangeActions(input) {
  const { openOrders, periods, toleranceDays, todayDate } = input;
  if (openOrders.length === 0) return [];
  const periodFor = (dateIso) => periods[weekIndexOn(periods, dateIso)] ?? { id: "", startDate: dateIso };
  const orders = walkOrderCoverage(input);
  const actions = [];
  for (const { order, consumed, holdsFloor, firstNeed } of orders) {
    const isPlannedOrder = Boolean(order.plannedOrderId);
    const target = {
      purchaseOrderLineId: order.purchaseOrderLineId ?? null,
      jobId: order.jobId ?? null,
      plannedOrderId: order.plannedOrderId ?? null,
      requiresManualAction: !isPlannedOrder && order.requiresManualAction,
      supplierId: order.supplierId ?? null,
      policyName: null,
      triggerValues: null,
      latestOrderDate: null
    };
    if (consumed <= 0) {
      const period = periodFor(order.dueDate);
      actions.push({
        ...target,
        type: "Cancel",
        periodId: period.id,
        suggestedQuantity: order.quantity,
        suggestedDate: order.dueDate,
        horizonDate: order.dueDate,
        isASAP: false,
        reason: "No remaining requirement for this order"
      });
      continue;
    }
    const frozen = isOrderFrozen(order, todayDate, input.leadTimeDays);
    if (firstNeed) {
      const needDate = laterDate(firstNeed.startDate, todayDate);
      const gap = daysLate(order, firstNeed, todayDate);
      const dateTarget = {
        ...target,
        requiresManualAction: !isPlannedOrder && (target.requiresManualAction || Boolean(order.dateIsPromised))
      };
      if (gap > toleranceDays && frozen) continue;
      if (gap > toleranceDays) {
        actions.push({
          ...dateTarget,
          type: "Expedite",
          periodId: firstNeed.periodId,
          suggestedQuantity: order.quantity,
          suggestedDate: needDate,
          horizonDate: earlierDate(order.dueDate, needDate),
          isASAP: daysBetween(firstNeed.startDate, todayDate) < 0,
          reason: `Needed ${gap} days earlier than its current date`
        });
        continue;
      }
      if (gap < -toleranceDays && !holdsFloor) {
        actions.push({
          ...dateTarget,
          type: "Defer",
          periodId: firstNeed.periodId,
          suggestedQuantity: order.quantity,
          suggestedDate: needDate,
          horizonDate: earlierDate(order.dueDate, needDate),
          isASAP: false,
          reason: `Not needed until ${-gap} days after its current date`
        });
        continue;
      }
    }
    if (!isPlannedOrder && !order.release && daysBetween(order.dueDate, todayDate) < 0) {
      const period = periodFor(order.dueDate);
      actions.push({
        ...target,
        type: "Overdue",
        periodId: period.id,
        suggestedQuantity: order.quantity,
        suggestedDate: order.dueDate,
        horizonDate: order.dueDate,
        isASAP: true,
        requiresManualAction: true,
        reason: "Overdue and still required"
      });
      continue;
    }
    if (frozen) continue;
    const required = round(consumed);
    const decreasedTo = quantityAfterApply(
      order,
      input.orderRules ? reducedOrderQuantity(required, order.quantity, input.orderRules) : required
    );
    if (round(order.quantity - decreasedTo) > 0) {
      const period = periodFor(order.dueDate);
      actions.push({
        ...target,
        type: "Decrease",
        periodId: period.id,
        suggestedQuantity: decreasedTo,
        suggestedDate: order.dueDate,
        horizonDate: order.dueDate,
        isASAP: false,
        reason: `Only ${required} of ${order.quantity} is required`
      });
    }
  }
  return actions;
}
function projectionsWithExpedites(args) {
  const { projections, periods, changeActions, openOrders } = args;
  const adjusted = [...projections];
  const weekOf = (dateIso) => weekIndexInHorizon(periods, dateIso) ?? periods.length;
  const needPeriodByOrder = /* @__PURE__ */ new Map();
  for (const action of changeActions) {
    if (action.type !== "Expedite") continue;
    const target = supplyTarget(action);
    if (target) needPeriodByOrder.set(target, action.periodId);
  }
  for (const [target, periodId] of args.firstNeedPeriods ?? []) {
    if (!needPeriodByOrder.has(target)) needPeriodByOrder.set(target, periodId);
  }
  for (const [target, periodId] of needPeriodByOrder) {
    const order = openOrders.find((o) => supplyTarget(o) === target);
    const needIndex = periods.findIndex((p) => p.id === periodId);
    if (!order || needIndex < 0) continue;
    const landIndex = Math.min(weekOf(order.dueDate), adjusted.length);
    for (let i = needIndex; i < landIndex; i++) {
      adjusted[i] = (adjusted[i] ?? 0) + order.quantity;
    }
  }
  return adjusted;
}
function convertOrdersToIncreases(args) {
  const { sizingCandidates, openOrders, changeActions, toleranceDays } = args;
  const maximumPerOrder = args.maximumPerOrder ?? 0;
  const asOfToday = (dateIso) => laterDate(dateIso, args.todayDate);
  const targeted = new Set(changeActions.map((a) => supplyTarget(a) ?? ""));
  const used = /* @__PURE__ */ new Set();
  return sizingCandidates.map((candidate) => {
    if (candidate.type !== "Order" && candidate.type !== "Make") {
      return candidate;
    }
    const match = openOrders.find((order) => {
      const ref = supplyTarget(order) ?? "";
      if (!ref || targeted.has(ref) || used.has(ref)) return false;
      const isBuy = order.plannedOrderId ? order.orderType === "Buy" : Boolean(order.purchaseOrderLineId);
      const isMake = order.plannedOrderId ? order.orderType === "Make" : Boolean(order.jobId);
      if (candidate.type === "Order" && !isBuy) return false;
      if (candidate.type === "Make" && !isMake) return false;
      if (isOrderFrozen(order, args.todayDate, args.leadTimeDays)) return false;
      if (maximumPerOrder > 0 && round(
        quantityAfterApply(
          order,
          order.quantity + candidate.suggestedQuantity
        )
      ) > maximumPerOrder) {
        return false;
      }
      return Math.abs(
        daysBetween(
          asOfToday(order.dueDate),
          asOfToday(candidate.suggestedDate)
        )
      ) <= toleranceDays;
    });
    if (!match) return candidate;
    const increasedTo = quantityAfterApply(
      match,
      match.quantity + candidate.suggestedQuantity
    );
    if (round(increasedTo - match.quantity) <= 0) return candidate;
    used.add(supplyTarget(match) ?? "");
    return {
      ...candidate,
      type: "Increase",
      purchaseOrderLineId: match.purchaseOrderLineId ?? null,
      jobId: match.jobId ?? null,
      plannedOrderId: match.plannedOrderId ?? null,
      // planning changes a planned order itself
      requiresManualAction: !match.plannedOrderId && match.requiresManualAction,
      // the line's own supplier — the candidate carries the item's preferred
      // one, which need not be who this PO is with
      supplierId: match.supplierId ?? null,
      horizonDate: earlierDate(match.dueDate, candidate.suggestedDate),
      suggestedQuantity: increasedTo,
      reason: `Increase from ${match.quantity} to cover a shortfall of ${round(candidate.suggestedQuantity)}`
    };
  });
}
function policyFloorFor(row) {
  if (row.supersessionMode === "Stock Only") {
    return Number(row.minimumReserveQuantity) || 0;
  }
  switch (row.reorderingPolicy) {
    case "Demand-Based Reorder":
      return Number(row.demandAccumulationSafetyStock) || 0;
    case "Fixed Reorder Quantity":
      return Number(row.reorderPoint) || 0;
    // Maximum Quantity orders up to the maximum, so every order up to it is
    // wanted: holding only the reorder point offered the rest for Cancel.
    case "Maximum Quantity":
      return Math.max(
        Number(row.reorderPoint) || 0,
        Number(row.maximumInventoryQuantity) || 0
      );
    default:
      return 0;
  }
}
function planningPolicyRowOf(row) {
  return {
    reorderingPolicy: row.reorderingPolicy,
    reorderPoint: Number(row.reorderPoint) || 0,
    reorderQuantity: Number(row.reorderQuantity) || 0,
    minimumOrderQuantity: Number(row.minimumOrderQuantity) || 0,
    maximumOrderQuantity: Number(row.maximumOrderQuantity) || 0,
    orderMultiple: Number(row.orderMultiple) || 0,
    lotSize: Number(row.lotSize) || 0,
    maximumInventoryQuantity: Number(row.maximumInventoryQuantity) || 0,
    demandAccumulationPeriod: Number(row.demandAccumulationPeriod) || 1,
    demandAccumulationSafetyStock: Number(row.demandAccumulationSafetyStock) || 0,
    leadTime: Number(row.leadTime) || 0
  };
}
function drawsByPeriod(draws) {
  const drawByPeriod = /* @__PURE__ */ new Map();
  for (const draw of draws) {
    if (draw.quantity <= 0) continue;
    drawByPeriod.set(
      draw.periodId,
      (drawByPeriod.get(draw.periodId) ?? 0) + draw.quantity
    );
  }
  return drawByPeriod;
}
function sizedFrom(projections, earliestIndex) {
  if (!earliestIndex || earliestIndex <= 0) return projections;
  const last = Math.min(earliestIndex, projections.length - 1);
  const reachable = projections[last] ?? 0;
  return projections.map(
    (value, i) => i < last ? Math.max(value, reachable) : value
  );
}
function sizeRowSupply(input) {
  const {
    kind,
    isProjectSegment,
    periods,
    demandByPeriod,
    openOrders,
    policy,
    toleranceDays,
    todayDate
  } = input;
  const drawByPeriod = drawsByPeriod(isProjectSegment ? input.draws : []);
  const drawTotal = [...drawByPeriod.values()].reduce((a, b) => a + b, 0);
  const demandPeriods = periods.filter((p) => (demandByPeriod.get(p.id) ?? 0) > 0).map((p) => ({
    periodId: p.id,
    startDate: p.startDate,
    quantity: demandByPeriod.get(p.id) ?? 0
  }));
  const coverageInput = {
    onHand: input.onHand + drawTotal,
    demandPeriods,
    openOrders,
    periods,
    policyFloor: isProjectSegment ? 0 : policyFloorFor({
      ...policy,
      supersessionMode: input.supersessionMode,
      minimumReserveQuantity: input.minimumReserveQuantity
    })
  };
  const { leadTime: leadTime2 } = policy;
  const sizingPolicy = isProjectSegment ? "Demand-Based Reorder" : policy.reorderingPolicy;
  const sizingParams = isProjectSegment ? {
    reorderPoint: 0,
    reorderQuantity: 0,
    minimumOrderQuantity: 0,
    maximumOrderQuantity: 0,
    orderMultiple: 0,
    lotSize: 0,
    maximumInventoryQuantity: 0,
    demandAccumulationPeriod: 1,
    demandAccumulationSafetyStock: 0,
    leadTime: leadTime2
  } : {
    reorderPoint: policy.reorderPoint,
    reorderQuantity: policy.reorderQuantity,
    minimumOrderQuantity: policy.minimumOrderQuantity,
    maximumOrderQuantity: policy.maximumOrderQuantity,
    orderMultiple: policy.orderMultiple,
    lotSize: policy.lotSize,
    maximumInventoryQuantity: policy.maximumInventoryQuantity,
    demandAccumulationPeriod: policy.demandAccumulationPeriod,
    demandAccumulationSafetyStock: policy.demandAccumulationSafetyStock,
    leadTime: leadTime2
  };
  const orderRules = orderSizingRules(
    !isProjectSegment && input.supersessionMode === "Stock Only" ? "Stock Only" : sizingPolicy,
    sizingParams
  );
  const changeActions = deriveChangeActions({
    ...coverageInput,
    toleranceDays,
    todayDate,
    orderRules,
    leadTimeDays: leadTime2
  });
  let sizing = [];
  if (!isProjectSegment && input.supersessionMode === "Stock Only") {
    const shortfall = Math.max(0, Number(input.quantityToOrder) || 0);
    const firstPeriod = periods[0];
    if (shortfall > 0 && firstPeriod) {
      const startDate = $fae977aafc393c5c$export$6b862160d295c8e(firstPeriod.startDate).subtract({ days: leadTime2 }).toString();
      sizing = [
        {
          type: kind,
          periodId: firstPeriod.id,
          suggestedQuantity: shortfall,
          suggestedDate: firstPeriod.startDate,
          horizonDate: firstPeriod.startDate,
          latestOrderDate: startDate,
          isASAP: daysBetween(startDate, todayDate) < 0,
          purchaseOrderLineId: null,
          jobId: null,
          plannedOrderId: null,
          requiresManualAction: false,
          supplierId: kind === "Order" ? input.preferredSupplierId : null,
          policyName: "Stock Only",
          reason: "Below the minimum reserve for a superseded item",
          triggerValues: {
            projectedStock: Number(input.quantityOnHand) || 0,
            reorderPoint: Number(input.minimumReserveQuantity) || 0,
            leadTime: leadTime2
          }
        }
      ];
    }
  } else {
    let drawn = 0;
    const projected = periods.map((p, i) => {
      drawn += drawByPeriod.get(p.id) ?? 0;
      return (input.projections[i] ?? 0) + drawn;
    });
    const projections = sizedFrom(
      projectionsWithExpedites({
        projections: projected,
        periods,
        changeActions,
        openOrders,
        firstNeedPeriods: firstNeedPeriodByOrder(coverageInput, {
          toleranceDays,
          todayDate,
          leadTimeDays: leadTime2
        })
      }),
      input.earliestNewSupplyIndex
    );
    sizing = computePlanningOrders({
      reorderingPolicy: sizingPolicy,
      periods,
      projections,
      todayDate,
      params: sizingParams
    }).map((order) => ({
      type: kind,
      periodId: order.periodId,
      suggestedQuantity: order.quantity,
      suggestedDate: order.dueDate,
      horizonDate: order.dueDate,
      latestOrderDate: order.startDate,
      isASAP: order.isASAP,
      purchaseOrderLineId: null,
      jobId: null,
      plannedOrderId: null,
      requiresManualAction: false,
      supplierId: kind === "Order" ? input.preferredSupplierId : null,
      policyName: isProjectSegment ? "Lot-for-Lot" : order.policyName,
      reason: null,
      triggerValues: isProjectSegment ? {
        projectedStock: order.triggerValues.projectedStock,
        leadTime: leadTime2
      } : order.triggerValues
    }));
  }
  const newSupply = convertOrdersToIncreases({
    sizingCandidates: sizing,
    openOrders,
    changeActions,
    toleranceDays,
    todayDate,
    maximumPerOrder: orderRules.maximum,
    leadTimeDays: leadTime2
  });
  return { changeActions, newSupply };
}

// ../../carbon-org/carbon/packages/planning/src/mrp/supply-date.ts
var ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
function documentDate(value, field) {
  if (!ISO_DATE.test(value)) {
    throw new Error(
      `${field} is not an ISO calendar date (YYYY-MM-DD): ${JSON.stringify(value)}`
    );
  }
  return value;
}
var DEFAULT_LEAD_TIME_DAYS = 7;
function purchaseOrderLineArrivalDate(line, todayIso) {
  if (line.promisedDate) return documentDate(line.promisedDate, "promisedDate");
  if (line.dueDate) return documentDate(line.dueDate, "dueDate");
  return $fae977aafc393c5c$export$6b862160d295c8e(line.orderDate ?? todayIso).add({ days: line.leadTime ?? DEFAULT_LEAD_TIME_DAYS }).toString();
}
var NO_DEADLINE_DAYS = 30;
function jobCompletionDate(job2, todayIso) {
  if (job2.dueDate) return documentDate(job2.dueDate, "dueDate");
  if (job2.deadlineType === "No Deadline") {
    return $fae977aafc393c5c$export$6b862160d295c8e(todayIso).add({ days: NO_DEADLINE_DAYS }).toString();
  }
  return todayIso;
}

// ../../carbon-org/carbon/packages/planning/src/mrp/open-supply-orders.ts
function itemLocationSegmentKey(itemId, locationId2, segmentId = COMMON_SEGMENT) {
  return itemId + KEY_SEP + locationId2 + KEY_SEP + segmentId;
}
function isCommittedPurchaseOrderStatus(status) {
  return status !== "Planned" && status !== "Draft";
}
function isCommittedJobStatus(status) {
  return status === "Ready" || status === "In Progress" || status === "Paused";
}
function releaseByDate(dueDate, leadTimeDays) {
  return $fae977aafc393c5c$export$6b862160d295c8e(dueDate).subtract({ days: Math.max(leadTimeDays, 0) + 1 }).toString();
}
function earlierRelease(a, b) {
  return a && daysBetween(a.date, b.date) <= 0 ? a : b;
}
function buildOpenSupplyOrders(args) {
  const {
    poLineRows,
    jobRows,
    jobDetailsById,
    conversionFactorByLineId,
    todayDate
  } = args;
  const openOrdersByItemLocation = /* @__PURE__ */ new Map();
  const pushOrder = (key, order) => {
    const list = openOrdersByItemLocation.get(key) ?? [];
    list.push(order);
    openOrdersByItemLocation.set(key, list);
  };
  const releaseByPurchaseOrder = /* @__PURE__ */ new Map();
  for (const line of poLineRows) {
    if (line.status !== "Planned" || !line.purchaseOrderId) continue;
    if ((Number(line.quantityToReceive) || 0) <= 0) continue;
    const dueDate = purchaseOrderLineArrivalDate(line, todayDate);
    const leadTime2 = Number(line.leadTime) || 0;
    releaseByPurchaseOrder.set(
      line.purchaseOrderId,
      earlierRelease(releaseByPurchaseOrder.get(line.purchaseOrderId), {
        date: releaseByDate(dueDate, leadTime2),
        dueDate,
        leadTime: leadTime2
      })
    );
  }
  for (const line of poLineRows) {
    if (!line.id || !line.itemId || !line.locationId) continue;
    const quantity = Number(line.quantityToReceive) || 0;
    if (quantity <= 0) continue;
    const dueDate = purchaseOrderLineArrivalDate(line, todayDate);
    pushOrder(
      itemLocationSegmentKey(
        line.itemId,
        line.locationId,
        line.planningSegmentId || COMMON_SEGMENT
      ),
      {
        purchaseOrderLineId: line.id,
        quantity,
        dueDate,
        requiresManualAction: isCommittedPurchaseOrderStatus(line.status),
        dateIsPromised: Boolean(line.promisedDate),
        supplierId: line.supplierId,
        conversionFactor: conversionFactorByLineId.get(line.id) ?? 1,
        release: line.status === "Planned" && line.purchaseOrderId ? releaseByPurchaseOrder.get(line.purchaseOrderId) ?? null : null
      }
    );
  }
  for (const job2 of jobRows) {
    if (!job2.id || !job2.itemId || !job2.locationId) continue;
    const details = jobDetailsById.get(job2.id);
    const quantity = Number(job2.quantityToReceive) || 0;
    if (quantity <= 0) continue;
    const dueDate = jobCompletionDate(job2, todayDate);
    const leadTime2 = Number(job2.leadTime) || 0;
    pushOrder(
      itemLocationSegmentKey(
        job2.itemId,
        job2.locationId,
        job2.planningSegmentId || COMMON_SEGMENT
      ),
      {
        jobId: job2.id,
        quantity,
        dueDate,
        requiresManualAction: isCommittedJobStatus(details?.status),
        release: details?.status === "Planned" ? { date: releaseByDate(dueDate, leadTime2), dueDate, leadTime: leadTime2 } : null
      }
    );
  }
  return openOrdersByItemLocation;
}

// ../../carbon-org/carbon/packages/planning/src/mrp/bom-children.ts
function bomChildren(materials) {
  const children = [];
  for (const mat of materials) {
    const quantity = Number(mat.quantity);
    if (!(quantity > 0)) continue;
    children.push({
      itemId: mat.itemId,
      quantity,
      methodType: mat.methodType
    });
  }
  return children;
}

// ../../carbon-org/carbon/packages/planning/src/mrp/forecast-consumption.ts
function consumeForecast(args) {
  const { forecast, actuals, window } = args;
  const remaining = /* @__PURE__ */ new Map();
  const consumedByPeriod = /* @__PURE__ */ new Map();
  for (const [periodIndex, quantity] of forecast) {
    remaining.set(periodIndex, Math.max(quantity, 0));
    consumedByPeriod.set(periodIndex, 0);
  }
  const actualIndices = [...actuals.keys()].sort((a, b) => a - b);
  for (const periodIndex of actualIndices) {
    let quantity = actuals.get(periodIndex) ?? 0;
    if (quantity <= 0) continue;
    const candidates = [periodIndex];
    for (let back = 1; back <= window.backwardPeriods; back++) {
      const candidate = periodIndex - back;
      if (candidate < 0) break;
      candidates.push(candidate);
    }
    for (let forward = 1; forward <= window.forwardPeriods; forward++) {
      candidates.push(periodIndex + forward);
    }
    for (const candidate of candidates) {
      if (quantity <= 0) break;
      const available = remaining.get(candidate) ?? 0;
      if (available <= 0) continue;
      const take = Math.min(quantity, available);
      remaining.set(candidate, available - take);
      consumedByPeriod.set(
        candidate,
        (consumedByPeriod.get(candidate) ?? 0) + take
      );
      quantity -= take;
    }
  }
  const remainderByPeriod = /* @__PURE__ */ new Map();
  for (const [periodIndex] of consumedByPeriod) {
    remainderByPeriod.set(periodIndex, remaining.get(periodIndex) ?? 0);
  }
  return { consumedByPeriod, remainderByPeriod };
}
function actualConsumesForecast(date, firstPeriodStart) {
  return !date || date.compare(firstPeriodStart) >= 0;
}

// ../../carbon-org/carbon/packages/utils/src/planning-time-fence.ts
function resolvePlanningTimeFenceDays(itemFenceDays, locationFenceDays) {
  return Math.max(0, Number(itemFenceDays ?? locationFenceDays ?? 0) || 0);
}
function planningTimeFenceDate(todayDate, fenceDays) {
  return $fae977aafc393c5c$export$6b862160d295c8e(todayDate).add({ days: fenceDays }).toString();
}
function isPlannedOrderHeld(order, fenceDays, todayDate) {
  if (order.status === "Firm") return true;
  if (order.status !== "Planned" || fenceDays <= 0) return false;
  return $fae977aafc393c5c$export$6b862160d295c8e(order.releaseDate).compare(
    $fae977aafc393c5c$export$6b862160d295c8e(planningTimeFenceDate(todayDate, fenceDays))
  ) <= 0;
}
function plannedOrderWeekIndex(dueDate, weeks, todayDate) {
  const due = $fae977aafc393c5c$export$6b862160d295c8e(dueDate);
  if (weeks.length === 0) return null;
  if (due.compare($fae977aafc393c5c$export$6b862160d295c8e(todayDate)) < 0) return 0;
  const index = weeks.findIndex(
    (week) => $fae977aafc393c5c$export$6b862160d295c8e(week.startDate).compare(due) <= 0 && $fae977aafc393c5c$export$6b862160d295c8e(week.endDate).compare(due) >= 0
  );
  return index < 0 ? null : index;
}

// ../../carbon-org/carbon/packages/planning/src/mrp/planned-orders.ts
function plannedOrderNaturalKey(order) {
  return [
    order.itemId,
    order.locationId,
    order.planningSegmentId,
    order.orderType,
    order.periodId,
    String(order.splitIndex)
  ].join(KEY_SEP);
}
function hasBufferPolicy(policy) {
  return policy.reorderPoint > 0 && (policy.reorderingPolicy === "Fixed Reorder Quantity" || policy.reorderingPolicy === "Maximum Quantity");
}
function createPlanSupply(inputs) {
  const { periods, todayDate } = inputs;
  const sizingPeriods = periods.map((p) => ({
    id: p.id,
    startDate: p.startDate
  }));
  const periodIndexById = new Map(periods.map((p, i) => [p.id, i]));
  const periodIndexOn = (dateIso) => weekIndexOn(periods, dateIso);
  const weekIndexOf = (dueDate) => plannedOrderWeekIndex(dueDate, periods, todayDate);
  const policyByKey = /* @__PURE__ */ new Map();
  for (const policy of inputs.planningPolicies) {
    policyByKey.set(
      makeLocationItemKey(policy.locationId, policy.itemId),
      policy
    );
  }
  const eligibleOf = (locationId2, itemId) => {
    if (inputs.supersededItemIds.has(itemId)) return null;
    if (inputs.inlineProductionItemIds.has(itemId)) return null;
    const policy = policyByKey.get(makeLocationItemKey(locationId2, itemId));
    if (!policy || !policy.active) return null;
    if (policy.itemTrackingType === "Non-Inventory") return null;
    const orderType = effectiveReplenishment(policy.replenishmentSystem);
    if (!orderType) return null;
    const kind = orderType === "Make" ? "Make" : "Order";
    return { policy, kind, orderType };
  };
  const fenceDaysAt = (locationId2, itemId) => resolvePlanningTimeFenceDays(
    policyByKey.get(makeLocationItemKey(locationId2, itemId))?.planningTimeFenceDays,
    inputs.locationTimeFenceDays.get(locationId2)
  );
  const heldByKey = /* @__PURE__ */ new Map();
  const ineligibleHeld = [];
  const reservedHeld = [];
  for (const order of inputs.existingPlannedOrders) {
    if ((order.planningSegmentId || COMMON_SEGMENT) !== COMMON_SEGMENT) {
      continue;
    }
    const eligible = eligibleOf(order.locationId, order.itemId);
    const fenceDays = fenceDaysAt(order.locationId, order.itemId);
    if (!eligible) {
      if (isPlannedOrderHeld(order, fenceDays, todayDate)) {
        ineligibleHeld.push({
          order,
          reason: "Item is no longer planned by MRP"
        });
      }
      continue;
    }
    if (!isPlannedOrderHeld(order, fenceDays, todayDate)) {
      continue;
    }
    if (order.orderType !== "Make" && order.orderType !== "Buy") {
      reservedHeld.push(order);
      continue;
    }
    const wrongType = wrongTypeReason(order.orderType, eligible.kind);
    if (wrongType) {
      ineligibleHeld.push({ order, reason: wrongType });
      continue;
    }
    const key = makeLocationItemKey(order.locationId, order.itemId);
    const list = heldByKey.get(key) ?? [];
    list.push(order);
    heldByKey.set(key, list);
  }
  const extraPlanningKeys = /* @__PURE__ */ new Set();
  for (const [key, policy] of policyByKey) {
    if (!eligibleOf(policy.locationId, policy.itemId)) continue;
    if (hasBufferPolicy(policy)) extraPlanningKeys.add(key);
  }
  for (const key of heldByKey.keys()) extraPlanningKeys.add(key);
  const plannedOrders = [];
  const plannedOrderSignals = [];
  const plannedOrderChangeActions = ineligibleHeld.map(({ order, reason }) => ({
    itemId: order.itemId,
    locationId: order.locationId,
    planningSegmentId: COMMON_SEGMENT,
    type: "Cancel",
    periodId: periods[periodIndexOn(order.dueDate)]?.id ?? order.periodId,
    suggestedQuantity: order.quantity,
    suggestedDate: order.dueDate,
    horizonDate: order.dueDate,
    latestOrderDate: null,
    isASAP: false,
    purchaseOrderLineId: null,
    jobId: null,
    plannedOrderId: order.id,
    requiresManualAction: false,
    supplierId: order.orderType === "Buy" ? order.supplierId : null,
    policyName: null,
    reason,
    triggerValues: null
  }));
  const newSupplyByRow = /* @__PURE__ */ new Map();
  const documentChangeActionsByRow = /* @__PURE__ */ new Map();
  const planSupply = (args) => {
    const { locationId: locationId2, itemId } = args;
    if (args.segmentId !== COMMON_SEGMENT) return null;
    const eligible = eligibleOf(locationId2, itemId);
    if (!eligible) return null;
    const { policy, kind, orderType } = eligible;
    const { leadTime: leadTime2 } = policy;
    const scrapRate = inputs.scrapRateByItem.get(itemId) ?? 0;
    const explosionOf = (quantity) => quantity + scrapAllowance(quantity, scrapRate);
    const fenceDays = fenceDaysAt(locationId2, itemId);
    const fenceDate = planningTimeFenceDate(todayDate, fenceDays);
    const rowKey = itemLocationSegmentKey(itemId, locationId2);
    const held = heldByKey.get(makeLocationItemKey(locationId2, itemId)) ?? [];
    const heldSupply = periods.map(() => 0);
    for (const order of held) {
      const index = weekIndexOf(order.dueDate);
      if (index === null) continue;
      heldSupply[index] = (heldSupply[index] ?? 0) + order.quantity;
    }
    let balance = args.onHand;
    const projections = periods.map((_, i) => {
      balance += (args.supplyByPeriod[i] ?? 0) + (heldSupply[i] ?? 0) - (args.grossByPeriod[i] ?? 0);
      return balance;
    });
    const demandByPeriod = /* @__PURE__ */ new Map();
    for (const [i, period] of periods.entries()) {
      const gross = args.grossByPeriod[i] ?? 0;
      if (gross > 0) demandByPeriod.set(period.id, gross);
    }
    const heldOpenOrders = held.map((order) => ({
      plannedOrderId: order.id,
      orderType: order.orderType === "Make" ? "Make" : "Buy",
      quantity: order.quantity,
      dueDate: order.dueDate,
      requiresManualAction: false,
      supplierId: order.supplierId,
      release: null
    }));
    const openOrders = [
      ...inputs.openSupplyOrders.get(rowKey) ?? [],
      ...heldOpenOrders
    ];
    const { changeActions, newSupply } = sizeRowSupply({
      kind,
      isProjectSegment: false,
      supersessionMode: null,
      quantityToOrder: 0,
      minimumReserveQuantity: 0,
      quantityOnHand: args.onHand,
      onHand: args.onHand,
      draws: [],
      periods: sizingPeriods,
      projections,
      demandByPeriod,
      openOrders,
      policy,
      preferredSupplierId: inputs.preferredSupplierByItem.get(itemId) ?? null,
      toleranceDays: inputs.toleranceDays,
      todayDate,
      // A new order starts at the fence end at the earliest, so it arrives a
      // lead time later. Sized on the stock before then, a floor a held order
      // covers from that date read as short on every run, and each run added
      // another order the fence moved onto the same date.
      earliestNewSupplyIndex: fenceDays > 0 ? periodIndexOn(addDays(fenceDate, leadTime2)) : void 0
    });
    documentChangeActionsByRow.set(
      rowKey,
      changeActions.filter(
        (action) => action.purchaseOrderLineId || action.jobId
      )
    );
    for (const action of changeActions) {
      if (!action.plannedOrderId) continue;
      plannedOrderChangeActions.push({
        ...action,
        itemId,
        locationId: locationId2,
        planningSegmentId: COMMON_SEGMENT
      });
    }
    const fencedFrom = /* @__PURE__ */ new Map();
    const shifted = newSupply.map((candidate) => {
      if (!isNewOrder(candidate) || fenceDays <= 0) return candidate;
      const startDate = candidate.latestOrderDate ?? candidate.suggestedDate;
      const days = daysBetween(fenceDate, startDate);
      if (days <= 0) return candidate;
      const dueDate = addDays(candidate.suggestedDate, days);
      const moved = {
        ...candidate,
        periodId: periods[periodIndexOn(dueDate)]?.id ?? candidate.periodId,
        suggestedDate: dueDate,
        horizonDate: dueDate,
        latestOrderDate: fenceDate,
        isASAP: false
      };
      fencedFrom.set(moved, candidate);
      return moved;
    });
    const takenSplits = new Set(
      held.filter(
        (order) => order.status === "Planned" && order.orderType === orderType
      ).map((order) => order.periodId + KEY_SEP + order.splitIndex)
    );
    const newOrders = shifted.filter(isNewOrder);
    const ordered = [...newOrders].sort(
      (a, b) => daysBetween(a.suggestedDate, b.suggestedDate) || a.suggestedQuantity - b.suggestedQuantity
    );
    const splitIndexOf = /* @__PURE__ */ new Map();
    const nextSplit = /* @__PURE__ */ new Map();
    for (const candidate of ordered) {
      let index = nextSplit.get(candidate.periodId) ?? 0;
      while (takenSplits.has(candidate.periodId + KEY_SEP + index)) index++;
      splitIndexOf.set(candidate, index);
      nextSplit.set(candidate.periodId, index + 1);
    }
    const explosions = [];
    const { lowLevelCode } = args;
    const rowSupply = shifted.map((candidate) => {
      if (!isNewOrder(candidate)) return candidate;
      const splitIndex = splitIndexOf.get(candidate) ?? 0;
      const naturalKey = plannedOrderNaturalKey({
        itemId,
        locationId: locationId2,
        planningSegmentId: COMMON_SEGMENT,
        orderType,
        periodId: candidate.periodId,
        splitIndex
      });
      const quantity = round(candidate.suggestedQuantity);
      const scrapQuantity = orderType === "Make" ? scrapAllowance(quantity, scrapRate) : 0;
      const explosionQuantity = orderType === "Make" ? quantity + scrapQuantity : 0;
      const releaseDate = candidate.latestOrderDate ?? candidate.suggestedDate;
      plannedOrders.push({
        naturalKey,
        itemId,
        locationId: locationId2,
        planningSegmentId: COMMON_SEGMENT,
        orderType,
        quantity,
        scrapQuantity,
        dueDate: candidate.suggestedDate,
        releaseDate,
        periodId: candidate.periodId,
        splitIndex,
        lowLevelCode,
        supplierId: candidate.supplierId,
        quantityTrace: {
          policyName: candidate.policyName,
          triggerValues: candidate.triggerValues,
          quantity,
          scrapQuantity,
          explosionQuantity
        }
      });
      const unfenced = fencedFrom.get(candidate);
      if (unfenced) {
        plannedOrderSignals.push({
          naturalKey,
          expediteTo: unfenced.suggestedDate
        });
      }
      if (orderType === "Make") {
        explosions.push({
          releasePeriodIndex: periodIndexOn(releaseDate),
          quantity: explosionQuantity,
          // the demand it was sized for, before the fence moved it
          contributorPeriodIndex: periodIndexById.get((unfenced ?? candidate).periodId) ?? 0
        });
      }
      return { ...candidate, plannedOrderKey: naturalKey };
    });
    const cancelledIds = new Set(
      changeActions.filter((action) => action.type === "Cancel").map((action) => action.plannedOrderId)
    );
    const heldOrderSupply = [];
    for (const order of held) {
      if (cancelledIds.has(order.id)) continue;
      if (order.orderType !== "Make" && order.orderType !== "Buy") continue;
      const index = weekIndexOf(order.dueDate);
      const period = index === null ? void 0 : periods[index];
      if (!period) continue;
      heldOrderSupply.push({
        type: order.orderType === "Make" ? "Make" : "Order",
        periodId: period.id,
        suggestedQuantity: order.quantity,
        suggestedDate: order.dueDate,
        horizonDate: order.dueDate,
        latestOrderDate: order.releaseDate,
        isASAP: daysBetween(order.releaseDate, todayDate) < 0,
        purchaseOrderLineId: null,
        jobId: null,
        plannedOrderId: order.id,
        plannedOrderKey: plannedOrderNaturalKey(order),
        requiresManualAction: false,
        supplierId: order.orderType === "Buy" ? order.supplierId : null,
        policyName: order.quantityTrace?.policyName ?? null,
        reason: null,
        triggerValues: order.quantityTrace?.triggerValues ?? null
      });
    }
    newSupplyByRow.set(rowKey, [...rowSupply, ...heldOrderSupply]);
    if (kind !== "Make") return { explosions: [] };
    for (const order of held) {
      if (order.orderType !== "Make") continue;
      if (weekIndexOf(order.dueDate) === null) continue;
      explosions.push({
        releasePeriodIndex: periodIndexOn(order.releaseDate),
        quantity: order.quantity + order.scrapQuantity,
        contributorPeriodIndex: periodIndexOn(order.dueDate)
      });
    }
    for (const candidate of rowSupply) {
      if (candidate.type !== "Increase") continue;
      const target = supplyTarget(candidate);
      const order = openOrders.find((o) => supplyTarget(o) === target);
      if (!order) continue;
      const isMakeOrder = order.plannedOrderId ? order.orderType === "Make" : Boolean(order.jobId);
      if (!isMakeOrder) continue;
      const heldOrder = order.plannedOrderId ? held.find((h) => h.id === order.plannedOrderId) : void 0;
      const before = heldOrder ? heldOrder.quantity + heldOrder.scrapQuantity : explosionOf(order.quantity);
      const delta = explosionOf(candidate.suggestedQuantity) - before;
      if (delta <= 0) continue;
      explosions.push({
        releasePeriodIndex: periodIndexOn(
          heldOrder?.releaseDate ?? addDays(order.dueDate, -leadTime2)
        ),
        quantity: delta,
        contributorPeriodIndex: periodIndexById.get(candidate.periodId) ?? 0
      });
    }
    return { explosions };
  };
  return {
    planSupply,
    extraPlanningKeys: [...extraPlanningKeys],
    result: () => ({
      plannedOrders,
      heldPlannedOrderIds: [
        ...[...heldByKey.values()].flat(),
        ...ineligibleHeld.map(({ order }) => order),
        ...reservedHeld
      ].map((order) => order.id),
      plannedOrderSignals,
      plannedOrderChangeActions,
      newSupplyByRow,
      documentChangeActionsByRow
    })
  };
}
function wrongTypeReason(orderType, kind) {
  if (orderType === "Make" && kind !== "Make") {
    return "The item is no longer made";
  }
  if (orderType === "Buy" && kind !== "Order") {
    return "The item is no longer bought";
  }
  return null;
}
function isNewOrder(candidate) {
  return (candidate.type === "Order" || candidate.type === "Make") && !supplyTarget(candidate);
}

// ../../carbon-org/carbon/packages/planning/src/mrp/plan-company.ts
function addTo(totals, key, quantity) {
  totals.set(key, (totals.get(key) ?? 0) + quantity);
}
function pushTo(lists, key, value) {
  const list = lists.get(key);
  if (list) list.push(value);
  else lists.set(key, [value]);
}
function planningSegmentOf(projectId, stockedProjectIds, groupByProject) {
  if (!projectId) return COMMON_SEGMENT;
  const group = groupByProject?.get(projectId);
  if (group) return group;
  return stockedProjectIds.has(projectId) ? projectId : COMMON_SEGMENT;
}
function groupByProjectOf(planningGroups) {
  const groupByProject = /* @__PURE__ */ new Map();
  for (const group of planningGroups ?? []) {
    for (const projectId of group.memberProjectIds) {
      groupByProject.set(projectId, group.id);
    }
  }
  return groupByProject;
}
function segmentColumn(segmentId) {
  return segmentId === COMMON_SEGMENT ? {} : { planningSegmentId: segmentId };
}
function planCompany(input) {
  const { companyId, userId, consumptionWindow } = input;
  const today = $fae977aafc393c5c$export$6b862160d295c8e(input.today);
  const periods = input.periods.map((p) => ({
    id: p.id,
    startDate: $fae977aafc393c5c$export$6b862160d295c8e(p.startDate),
    endDate: $fae977aafc393c5c$export$6b862160d295c8e(p.endDate)
  }));
  const locations = input.locationIds.map((id) => ({ id }));
  const replenishmentSystemByItem = /* @__PURE__ */ new Map();
  for (const item of input.items) {
    replenishmentSystemByItem.set(
      item.id,
      item.replenishmentSystem
    );
  }
  const leadTimeByItem = /* @__PURE__ */ new Map();
  for (const rep of input.replenishments) {
    leadTimeByItem.set(rep.itemId, rep.leadTime ?? DEFAULT_LEAD_TIME_DAYS);
  }
  const supersessionByItem = /* @__PURE__ */ new Map();
  for (const s of input.supersessions) {
    supersessionByItem.set(s.itemId, {
      supersessionMode: s.supersessionMode,
      successorItemId: s.successorItemId,
      successorEffectivityDate: s.successorEffectivityDate,
      conversionFactor: Number(s.conversionFactor ?? 1) || 1
    });
  }
  const redirectByItem = buildSupersessionRedirectMap(
    input.supersessions,
    today.toString()
  );
  const consumeFirstHops = buildConsumeFirstHops(
    input.supersessions,
    today.toString()
  );
  const stockedProjectIds = new Set(input.stockedProjectIds ?? []);
  const groupByProject = groupByProjectOf(input.planningGroups);
  const groupSegments = new Set(
    (input.planningGroups ?? []).map((group) => group.id)
  );
  const ungroupedSegments = new Set(input.ungroupedPlanningGroupIds ?? []);
  const segmentOf = (viewSegment, ownerProjectId) => {
    const segment = viewSegment ?? COMMON_SEGMENT;
    return ungroupedSegments.has(segment) ? planningSegmentOf(ownerProjectId, stockedProjectIds) : segment;
  };
  const memberAttribution = (segmentId, projectId, projectElementId, needDate) => groupSegments.has(segmentId) ? {
    ...projectId ? { projectId } : {},
    ...projectElementId ? { projectElementId } : {},
    needDate
  } : {};
  const baseInventoryByLocationItem = /* @__PURE__ */ new Map();
  for (const row of input.onHand) {
    if (row.itemId && row.locationId) {
      const key = makeLocationItemKey(
        row.locationId,
        row.itemId,
        planningSegmentOf(row.projectId, stockedProjectIds, groupByProject)
      );
      baseInventoryByLocationItem.set(
        key,
        (baseInventoryByLocationItem.get(key) ?? 0) + (Number(row.quantityOnHand) || 0)
      );
    }
  }
  const methodIdByItem = activeMethodIdByItem(input.activeMethods);
  const materialsByMethodId = /* @__PURE__ */ new Map();
  for (const mat of input.materials) {
    const existing = materialsByMethodId.get(mat.makeMethodId) ?? [];
    existing.push(mat);
    materialsByMethodId.set(mat.makeMethodId, existing);
  }
  const bomByItem = /* @__PURE__ */ new Map();
  for (const [itemId, methodId] of methodIdByItem) {
    const children = bomChildren(materialsByMethodId.get(methodId) ?? []);
    if (children.length > 0) {
      bomByItem.set(itemId, children);
    }
  }
  const jobSupplyByLocationPeriodItem = /* @__PURE__ */ new Map();
  for (const line of input.productionLines) {
    if (!line.itemId || !line.quantityToReceive || !line.locationId) continue;
    const dueDate = $fae977aafc393c5c$export$6b862160d295c8e(jobCompletionDate(line, today.toString()));
    const period = findPeriod(dueDate, today, periods);
    if (!period) continue;
    const periodKey = makeKey(
      line.locationId ?? "",
      period.id ?? "",
      line.itemId,
      segmentOf(line.planningSegmentId, line.ownerProjectId)
    );
    addTo(jobSupplyByLocationPeriodItem, periodKey, line.quantityToReceive);
  }
  const poSupplyByLocationPeriodItem = /* @__PURE__ */ new Map();
  for (const line of input.purchaseOrderLines) {
    if (!line.itemId || !line.quantityToReceive || !line.locationId) continue;
    const dueDate = $fae977aafc393c5c$export$6b862160d295c8e(
      purchaseOrderLineArrivalDate(line, today.toString())
    );
    const period = findPeriod(dueDate, today, periods);
    if (!period) continue;
    const periodKey = makeKey(
      line.locationId ?? "",
      period.id ?? "",
      line.itemId,
      segmentOf(line.planningSegmentId, line.ownerProjectId)
    );
    addTo(poSupplyByLocationPeriodItem, periodKey, line.quantityToReceive);
  }
  const borrowSupplyByLocationPeriodItem = /* @__PURE__ */ new Map();
  for (const borrow of input.projectBorrows ?? []) {
    if (!borrow.itemId || !borrow.locationId || !borrow.quantity) continue;
    if (borrow.quantity <= 0) continue;
    const period = borrowPeriod(borrow.paybackDueDate, today, periods);
    if (!period) continue;
    const periodKey = makeKey(
      borrow.locationId,
      period.id,
      borrow.itemId,
      segmentOf(borrow.lenderSegmentId, borrow.lenderProjectId)
    );
    addTo(borrowSupplyByLocationPeriodItem, periodKey, borrow.quantity);
  }
  const grossDemand = /* @__PURE__ */ new Map();
  const salesDemandByKey = /* @__PURE__ */ new Map();
  const jobMaterialDemandByKey = /* @__PURE__ */ new Map();
  const projectMaterialDemandByKey = /* @__PURE__ */ new Map();
  const borrowDemandByKey = /* @__PURE__ */ new Map();
  const topLevelContributors = /* @__PURE__ */ new Map();
  const periodIndexById = /* @__PURE__ */ new Map();
  periods.forEach((p, index) => {
    if (p.id) periodIndexById.set(p.id, index);
  });
  const consumptionActuals = /* @__PURE__ */ new Map();
  const firstPeriodStart = periods[0]?.startDate ?? today;
  const addConsumption = (locationId2, itemId, periodId, quantity) => {
    const periodIndex = periodIndexById.get(periodId);
    if (periodIndex === void 0 || quantity <= 0) return;
    const key = makeLocationItemKey(locationId2, itemId);
    const byPeriod = consumptionActuals.get(key) ?? /* @__PURE__ */ new Map();
    addTo(byPeriod, periodIndex, quantity);
    consumptionActuals.set(key, byPeriod);
  };
  const consumptionUpdates = [];
  for (const line of input.salesOrderLines) {
    const quantityToSend = line.quantityToSend ?? 0;
    const quantityToConsume = line.quantityToConsume ?? 0;
    if (!line.itemId || !line.locationId) continue;
    if (quantityToSend <= 0 && quantityToConsume <= 0) continue;
    const promiseDate = line.promisedDate ? $fae977aafc393c5c$export$6b862160d295c8e(line.promisedDate) : today;
    const period = findPeriod(promiseDate, today, periods);
    if (!period) continue;
    if (actualConsumesForecast(promiseDate, firstPeriodStart)) {
      addConsumption(
        line.locationId,
        line.itemId,
        period.id,
        quantityToConsume
      );
    }
    if (quantityToSend <= 0) continue;
    const key = makeKey(line.locationId ?? "", period.id ?? "", line.itemId);
    addTo(grossDemand, key, quantityToSend);
    const actualKey = makeActualKey(
      line.itemId,
      line.locationId ?? "",
      period.id ?? "",
      "Sales Order"
    );
    addTo(salesDemandByKey, actualKey, quantityToSend);
    if (line.id && line.itemId) {
      pushTo(topLevelContributors, key, {
        sourceType: "Sales Order",
        salesOrderLineId: line.id,
        parentItemId: line.itemId,
        quantity: quantityToSend
      });
    }
  }
  for (const line of input.jobMaterialLines) {
    if (!line.itemId || !line.quantityToIssue || !line.locationId) continue;
    const segmentId = segmentOf(line.planningSegmentId, line.ownerProjectId);
    const dueDate = line.dueDate ? $fae977aafc393c5c$export$6b862160d295c8e(line.dueDate) : today;
    const requiredDate = dueDate.add({
      days: -(line.leadTime ?? DEFAULT_LEAD_TIME_DAYS)
    });
    const period = findPeriod(requiredDate, today, periods);
    if (!period) continue;
    if (segmentId === COMMON_SEGMENT && actualConsumesForecast(dueDate, firstPeriodStart)) {
      addConsumption(
        line.locationId,
        line.itemId,
        period.id,
        line.quantityToIssue
      );
    }
    const key = makeKey(
      line.locationId ?? "",
      period.id ?? "",
      line.itemId,
      segmentId
    );
    addTo(grossDemand, key, line.quantityToIssue);
    const actualKey = makeActualKey(
      line.itemId,
      line.locationId ?? "",
      period.id ?? "",
      "Job Material",
      segmentId
    );
    addTo(jobMaterialDemandByKey, actualKey, line.quantityToIssue);
    if (line.jobId && line.itemId) {
      pushTo(topLevelContributors, key, {
        sourceType: "Job Material",
        jobId: line.jobId,
        parentItemId: line.itemId,
        quantity: line.quantityToIssue,
        perAssemblyQuantity: Number(line.quantityPerParent) || void 0,
        ...segmentId === COMMON_SEGMENT ? {} : { segmentId },
        // A grouped job has no project: its pegs split this demand later.
        ...memberAttribution(
          segmentId,
          line.ownerProjectId,
          line.projectElementId,
          requiredDate.toString()
        )
      });
    }
  }
  for (const line of input.projectMaterialLines ?? []) {
    if (!line.id || !line.itemId || !line.locationId || !line.quantity)
      continue;
    if (line.quantity <= 0) continue;
    const segmentId = segmentOf(line.planningSegmentId, line.projectId);
    const requiredDate = line.requiredDate ? $fae977aafc393c5c$export$6b862160d295c8e(line.requiredDate) : today;
    const period = findPeriod(requiredDate, today, periods);
    if (!period) continue;
    const key = makeKey(line.locationId, period.id, line.itemId, segmentId);
    addTo(grossDemand, key, line.quantity);
    const actualKey = makeActualKey(
      line.itemId,
      line.locationId,
      period.id,
      "Project Material",
      segmentId
    );
    addTo(projectMaterialDemandByKey, actualKey, line.quantity);
    pushTo(topLevelContributors, key, {
      sourceType: "Project Material",
      projectElementMaterialId: line.id,
      parentItemId: line.itemId,
      quantity: line.quantity,
      ...segmentId === COMMON_SEGMENT ? {} : { segmentId },
      ...memberAttribution(
        segmentId,
        line.projectId,
        line.projectElementId,
        requiredDate.toString()
      )
    });
  }
  for (const borrow of input.projectBorrows ?? []) {
    if (!borrow.itemId || !borrow.locationId || !borrow.quantity) continue;
    if (borrow.quantity <= 0) continue;
    const period = borrowPeriod(borrow.paybackDueDate, today, periods);
    if (!period) continue;
    const segmentId = segmentOf(
      borrow.borrowerSegmentId,
      borrow.borrowerProjectId
    );
    const key = makeKey(borrow.locationId, period.id, borrow.itemId, segmentId);
    addTo(grossDemand, key, borrow.quantity);
    if (groupSegments.has(segmentId) && borrow.id) {
      pushTo(topLevelContributors, key, {
        sourceType: "Project Borrow",
        projectBorrowId: borrow.id,
        parentItemId: borrow.itemId,
        quantity: borrow.quantity,
        segmentId,
        ...memberAttribution(
          segmentId,
          borrow.borrowerProjectId,
          null,
          borrow.paybackDueDate ?? today.toString()
        )
      });
    }
    const actualKey = makeActualKey(
      borrow.itemId,
      borrow.locationId,
      period.id,
      "Project Borrow",
      segmentId
    );
    addTo(borrowDemandByKey, actualKey, borrow.quantity);
  }
  const projectionsByLocationItem = /* @__PURE__ */ new Map();
  for (const projection of input.demandProjections) {
    if (!projection.itemId || !projection.locationId) continue;
    const locationItemKey = makeLocationItemKey(
      projection.locationId,
      projection.itemId
    );
    const rows = projectionsByLocationItem.get(locationItemKey) ?? [];
    rows.push(projection);
    projectionsByLocationItem.set(locationItemKey, rows);
  }
  const forecastExcluded = new Set(
    (input.forecastExcluded ?? []).map(
      (row) => makeLocationItemKey(row.locationId, row.itemId)
    )
  );
  for (const [locationItemKey, rows] of projectionsByLocationItem) {
    const excluded = forecastExcluded.has(locationItemKey);
    const forecast = /* @__PURE__ */ new Map();
    for (const projection of rows) {
      const periodIndex = periodIndexById.get(projection.periodId);
      if (periodIndex === void 0) continue;
      addTo(forecast, periodIndex, projection.forecastQuantity ?? 0);
    }
    const { consumedByPeriod, remainderByPeriod } = consumeForecast({
      forecast,
      actuals: consumptionActuals.get(locationItemKey) ?? /* @__PURE__ */ new Map(),
      window: consumptionWindow
    });
    for (const projection of rows) {
      const { itemId, locationId: locationId2, periodId } = projection;
      if (!itemId || !locationId2) continue;
      const periodIndex = periodIndexById.get(periodId);
      if (periodIndex === void 0) continue;
      consumptionUpdates.push({
        itemId,
        locationId: locationId2,
        periodId,
        consumedQuantity: round(consumedByPeriod.get(periodIndex) ?? 0)
      });
      const remainder = round(remainderByPeriod.get(periodIndex) ?? 0);
      if (excluded || remainder <= 0) continue;
      const key = makeKey(locationId2, periodId, itemId);
      addTo(grossDemand, key, remainder);
      const projectionId = projection.id;
      if (projectionId) {
        pushTo(topLevelContributors, key, {
          sourceType: "Demand Projection",
          demandProjectionId: projectionId,
          parentItemId: itemId,
          quantity: remainder
        });
      }
    }
  }
  const remainingConsumeFirstOnHand = /* @__PURE__ */ new Map();
  const redirectOrder = [];
  const ordered = /* @__PURE__ */ new Set();
  const orderAfterHops = (id) => {
    if (ordered.has(id) || !redirectByItem.has(id)) return;
    ordered.add(id);
    const next = consumeFirstHops.get(id)?.to;
    if (next) orderAfterHops(next);
    redirectOrder.push(id);
  };
  for (const id of redirectByItem.keys()) orderAfterHops(id);
  redirectOrder.reverse();
  for (const oldItemId of redirectOrder) {
    const collapsed = redirectByItem.get(oldItemId);
    const consumeOnHand = supersessionByItem.get(oldItemId)?.supersessionMode === "Consume First";
    const { to: successorId, factor } = (consumeOnHand ? consumeFirstHops.get(oldItemId) : void 0) ?? collapsed;
    for (const location of locations) {
      const locationItemKey = makeLocationItemKey(location.id, oldItemId);
      let oldOnHand = consumeOnHand ? baseInventoryByLocationItem.get(locationItemKey) ?? 0 : 0;
      for (const period of periods) {
        const oldKey = makeKey(location.id, period.id ?? "", oldItemId);
        const demand = grossDemand.get(oldKey);
        if (!demand) continue;
        const contributors = topLevelContributors.get(oldKey) ?? [];
        topLevelContributors.delete(oldKey);
        const netted = netConsumeFirstContributors({
          itemId: oldItemId,
          contributors,
          grossQty: demand,
          running: consumeOnHand ? oldOnHand : 0,
          factor,
          perAssemblyOf: (c) => c.perAssemblyQuantity ?? 0
        });
        const consumed = netted.consumed;
        if (consumeOnHand) oldOnHand = netted.running;
        const movedContributors = netted.moved;
        const redirect = (demand - consumed) * factor;
        grossDemand.delete(oldKey);
        const keptShare = demand > 0 ? consumed / demand : 1;
        const sumByType = (list, type) => list.filter((c) => c.sourceType === type).reduce((sum, c) => sum + c.quantity, 0);
        for (const [actuals, sourceType] of [
          [jobMaterialDemandByKey, "Job Material"],
          [salesDemandByKey, "Sales Order"],
          [projectMaterialDemandByKey, "Project Material"]
        ]) {
          const actualKey = makeActualKey(
            oldItemId,
            location.id,
            period.id ?? "",
            sourceType
          );
          const actual = actuals.get(actualKey);
          if (!actual) continue;
          const attributed = contributors.some(
            (c) => c.sourceType === sourceType
          );
          const kept = attributed ? Math.min(actual, sumByType(netted.kept, sourceType)) : actual * keptShare;
          if (kept > 0) actuals.set(actualKey, kept);
          else actuals.delete(actualKey);
          const moved = attributed ? sumByType(movedContributors, sourceType) : (actual - kept) * factor;
          if (moved > 0) {
            const newActualKey = makeActualKey(
              successorId,
              location.id,
              period.id ?? "",
              sourceType
            );
            addTo(actuals, newActualKey, moved);
          }
        }
        if (redirect > 0) {
          const newKey = makeKey(location.id, period.id ?? "", successorId);
          addTo(grossDemand, newKey, redirect);
          if (movedContributors.length > 0) {
            topLevelContributors.set(
              newKey,
              (topLevelContributors.get(newKey) ?? []).concat(movedContributors)
            );
          }
        }
      }
      if (consumeOnHand) {
        remainingConsumeFirstOnHand.set(locationItemKey, oldOnHand);
      }
    }
  }
  const jobAndPoSupplyByLocationPeriodItem = new Map(
    jobSupplyByLocationPeriodItem
  );
  for (const supply of [
    poSupplyByLocationPeriodItem,
    borrowSupplyByLocationPeriodItem
  ]) {
    for (const [key, qty] of supply) {
      addTo(jobAndPoSupplyByLocationPeriodItem, key, qty);
    }
  }
  const hasSegmentDemand = [...grossDemand.keys()].some(
    (key) => splitKey(key)[3] !== COMMON_SEGMENT
  );
  const segmentBomByItem = redirectByItem.size > 0 && hasSegmentDemand ? new Map(
    [...bomByItem].map(([itemId, children]) => [
      itemId,
      children.map((child) => ({ ...child }))
    ])
  ) : void 0;
  const consumeFirstRedirect = new Map(consumeFirstHops);
  if (redirectByItem.size > 0) {
    for (const children of bomByItem.values()) {
      for (const child of children) {
        const redirect = redirectByItem.get(child.itemId);
        if (!redirect) continue;
        if (supersessionByItem.get(child.itemId)?.supersessionMode === "Consume First") {
          continue;
        }
        child.redirectedFromItemId = child.itemId;
        child.itemId = redirect.to;
        child.quantity = child.quantity * redirect.factor;
      }
    }
  }
  const onHandForExplosion = new Map(baseInventoryByLocationItem);
  for (const [locationItemKey, remaining] of remainingConsumeFirstOnHand) {
    onHandForExplosion.set(locationItemKey, remaining);
  }
  const plannedSupply = input.plannedOrderInputs ? createPlanSupply({
    ...input.plannedOrderInputs,
    todayDate: today.toString(),
    periods: input.periods,
    supersededItemIds: new Set(input.supersessions.map((s) => s.itemId)),
    inlineProductionItemIds: inlineProductionItemIds(
      bomByItem,
      replenishmentSystemByItem
    )
  }) : null;
  const {
    bomDerivedDemand,
    demandContributors,
    cycleItemIds,
    commonSurplusDraws
  } = explodeBom({
    grossDemand,
    bomByItem,
    replenishmentSystemByItem,
    leadTimeByItem,
    periods: periods.map((p) => ({ id: p.id ?? "" })),
    onHandByLocationItem: onHandForExplosion,
    jobSupplyByLocationPeriodItem: jobAndPoSupplyByLocationPeriodItem,
    topLevelContributors,
    consumeFirstRedirect,
    commonSurplusBlocked: new Set(
      (input.commonSupplyBlocked ?? []).map(
        (row) => makeLocationItemKey(row.locationId, row.itemId)
      )
    ),
    demandExcluded: new Set(
      (input.demandExcluded ?? []).map(
        (row) => makeLocationItemKey(row.locationId, row.itemId)
      )
    ),
    // A surplus looks over the whole MRP window.
    horizonPeriods: periods.length,
    segmentBomByItem,
    groupSegments,
    ...plannedSupply ? {
      planSupply: plannedSupply.planSupply,
      extraPlanningKeys: plannedSupply.extraPlanningKeys,
      scrapRateByItem: new Map(input.plannedOrderInputs?.scrapRateByItem)
    } : {}
  });
  const groupPegInputs = groupSegments.size > 0 ? groupPegInputsOf({
    groupSegments,
    groupByProject,
    priorityByProject: new Map(
      (input.projectPriorities ?? []).map((row) => [
        row.projectId,
        row.priority
      ])
    ),
    today: today.toString(),
    contributorsByKey: [topLevelContributors, demandContributors],
    onHand: input.onHand,
    purchaseOrderLines: input.purchaseOrderLines.map((line) => ({
      id: line.id,
      itemId: line.itemId,
      locationId: line.locationId,
      segmentId: segmentOf(line.planningSegmentId, line.ownerProjectId),
      ownerProjectId: line.ownerProjectId ?? null,
      availableDate: purchaseOrderLineArrivalDate(line, today.toString()),
      quantity: line.quantityToReceive
    })),
    productionLines: input.productionLines.map((line) => ({
      id: line.id,
      itemId: line.itemId,
      locationId: line.locationId,
      segmentId: segmentOf(line.planningSegmentId, line.ownerProjectId),
      ownerProjectId: line.ownerProjectId ?? null,
      availableDate: jobCompletionDate(line, today.toString()),
      quantity: line.quantityToReceive
    }))
  }) : [];
  const demandForecastMap = /* @__PURE__ */ new Map();
  const demandForecastSourceInserts = [];
  for (const [key, qty] of bomDerivedDemand) {
    if (qty <= 0) continue;
    const [locationId2, periodId, itemId, segmentId] = splitKey(key);
    const segment = segmentColumn(segmentId);
    const forecastKey = makeKey(locationId2, periodId, itemId, segmentId);
    const existing = demandForecastMap.get(forecastKey);
    if (existing) {
      existing.forecastQuantity = Number(existing.forecastQuantity) + qty;
    } else {
      demandForecastMap.set(forecastKey, {
        itemId,
        locationId: locationId2,
        periodId,
        ...segment,
        forecastQuantity: qty,
        forecastMethod: "mrp",
        companyId,
        createdBy: userId,
        updatedBy: userId
      });
    }
    const contributors = demandContributors.get(key) ?? [];
    for (const c of contributors) {
      if (c.quantity <= 0) continue;
      if (c.sourceType !== "Job Material" && c.sourceType !== "Sales Order" && c.sourceType !== "Demand Projection") {
        continue;
      }
      demandForecastSourceInserts.push({
        itemId,
        locationId: locationId2,
        periodId,
        ...segment,
        sourceType: c.sourceType,
        jobId: c.sourceType === "Job Material" ? c.jobId : null,
        salesOrderLineId: c.sourceType === "Sales Order" ? c.salesOrderLineId : null,
        demandProjectionId: c.sourceType === "Demand Projection" ? c.demandProjectionId : null,
        parentItemId: c.parentItemId,
        quantity: c.quantity,
        redirectedFromItemId: c.redirectedFromItemId ?? null,
        companyId
      });
    }
  }
  const demandActualsMap = /* @__PURE__ */ new Map();
  const supplyActualsMap = /* @__PURE__ */ new Map();
  for (const existing of input.existingDemandActuals) {
    const segmentId = existing.planningSegmentId ?? COMMON_SEGMENT;
    const key = makeActualKey(
      existing.itemId,
      existing.locationId ?? "",
      existing.periodId,
      existing.sourceType,
      segmentId
    );
    demandActualsMap.set(key, {
      itemId: existing.itemId,
      locationId: existing.locationId,
      periodId: existing.periodId,
      ...segmentColumn(segmentId),
      actualQuantity: 0,
      sourceType: existing.sourceType,
      companyId,
      createdBy: userId,
      updatedBy: userId
    });
  }
  for (const [key, quantity] of salesDemandByKey) {
    if (quantity > 0) {
      const [itemId, locationId2, periodId, , segmentId] = splitActualKey(key);
      demandActualsMap.set(key, {
        itemId,
        locationId: locationId2,
        periodId,
        ...segmentColumn(segmentId),
        actualQuantity: quantity,
        sourceType: "Sales Order",
        companyId,
        createdBy: userId,
        updatedBy: userId
      });
    }
  }
  for (const [actuals, sourceType] of [
    [jobMaterialDemandByKey, "Job Material"],
    [projectMaterialDemandByKey, "Project Material"],
    [borrowDemandByKey, "Project Borrow"]
  ]) {
    for (const [key, quantity] of actuals) {
      if (quantity > 0) {
        const [itemId, locationId2, periodId, , segmentId] = splitActualKey(key);
        demandActualsMap.set(key, {
          itemId,
          locationId: locationId2,
          periodId,
          ...segmentColumn(segmentId),
          actualQuantity: quantity,
          sourceType,
          companyId,
          createdBy: userId,
          updatedBy: userId
        });
      }
    }
  }
  for (const existing of input.existingSupplyActuals) {
    const segmentId = existing.planningSegmentId ?? COMMON_SEGMENT;
    const key = makeActualKey(
      existing.itemId,
      existing.locationId ?? "",
      existing.periodId,
      existing.sourceType,
      segmentId
    );
    supplyActualsMap.set(key, {
      itemId: existing.itemId,
      locationId: existing.locationId,
      periodId: existing.periodId,
      ...segmentColumn(segmentId),
      actualQuantity: 0,
      sourceType: existing.sourceType,
      companyId,
      createdBy: userId,
      updatedBy: userId
    });
  }
  for (const [supply, sourceType] of [
    [jobSupplyByLocationPeriodItem, "Production Order"],
    [poSupplyByLocationPeriodItem, "Purchase Order"],
    [borrowSupplyByLocationPeriodItem, "Project Borrow"]
  ]) {
    for (const [key, quantity] of supply) {
      if (quantity > 0) {
        const [locationId2, periodId, itemId, segmentId] = splitKey(key);
        const actualKey = makeActualKey(
          itemId,
          locationId2,
          periodId,
          sourceType,
          segmentId
        );
        supplyActualsMap.set(actualKey, {
          itemId,
          locationId: locationId2,
          periodId,
          ...segmentColumn(segmentId),
          actualQuantity: quantity,
          sourceType,
          companyId,
          createdBy: userId,
          updatedBy: userId
        });
      }
    }
  }
  return {
    demandForecastUpserts: Array.from(demandForecastMap.values()),
    demandForecastSourceInserts,
    demandActualUpserts: Array.from(demandActualsMap.values()),
    supplyActualUpserts: Array.from(supplyActualsMap.values()),
    consumptionUpdates,
    cycleItemIds: [...cycleItemIds],
    commonSurplusDraws: [...commonSurplusDraws].map(([key, quantity]) => {
      const [locationId2, periodId, itemId, planningSegmentId2] = splitKey(key);
      return { itemId, locationId: locationId2, periodId, planningSegmentId: planningSegmentId2, quantity };
    }),
    groupPegInputs,
    ...plannedSupply?.result() ?? {
      plannedOrders: [],
      heldPlannedOrderIds: [],
      plannedOrderSignals: [],
      plannedOrderChangeActions: [],
      newSupplyByRow: /* @__PURE__ */ new Map(),
      documentChangeActionsByRow: /* @__PURE__ */ new Map()
    }
  };
}
function inlineProductionItemIds(bomByItem, replenishmentSystemByItem) {
  const itemIds = /* @__PURE__ */ new Set();
  for (const children of bomByItem.values()) {
    for (const child of children) {
      if (isInlineProduction(child, replenishmentSystemByItem.get(child.itemId))) {
        itemIds.add(child.itemId);
      }
    }
  }
  return itemIds;
}
function pegSourceOf(contributor) {
  switch (contributor.sourceType) {
    case "Job Material":
      return { sourceType: "Job Material", sourceId: contributor.jobId };
    case "Project Material":
      return {
        sourceType: "Project Material",
        sourceId: contributor.projectElementMaterialId
      };
    case "Project Borrow":
      return {
        sourceType: "Project Borrow",
        sourceId: contributor.projectBorrowId
      };
    case "Sales Order":
      return {
        sourceType: "Sales Order",
        sourceId: contributor.salesOrderLineId
      };
    default:
      return null;
  }
}
function groupPegInputsOf(args) {
  const inputs = /* @__PURE__ */ new Map();
  const inputFor = (groupId, itemId, locationId2) => {
    const key = [groupId, itemId, locationId2].join(KEY_SEP);
    let input = inputs.get(key);
    if (!input) {
      input = {
        planningGroupId: groupId,
        itemId,
        locationId: locationId2,
        demands: [],
        supplies: []
      };
      inputs.set(key, input);
    }
    return input;
  };
  for (const contributorsByKey of args.contributorsByKey) {
    for (const [key, contributors] of contributorsByKey) {
      const [locationId2, , itemId, segmentId] = splitKey(key);
      if (!args.groupSegments.has(segmentId)) continue;
      for (const contributor of contributors) {
        const source = pegSourceOf(contributor);
        if (!source || contributor.quantity <= 0) continue;
        const projectId = contributor.projectId ?? "";
        const demand = {
          projectId,
          projectElementId: contributor.projectElementId ?? null,
          priority: args.priorityByProject.get(projectId) ?? 100,
          ...source,
          needDate: contributor.needDate ?? args.today,
          quantity: contributor.quantity
        };
        if (!projectId && contributor.sourceType === "Job Material") {
          demand.parentSupply = {
            supplyType: "Job",
            supplyId: contributor.jobId
          };
        }
        inputFor(segmentId, itemId, locationId2).demands.push(demand);
      }
    }
  }
  for (const row of args.onHand) {
    const groupId = row.projectId ? args.groupByProject.get(row.projectId) : void 0;
    const quantity = Number(row.quantityOnHand) || 0;
    if (!groupId || !row.itemId || !row.locationId || quantity <= 0) continue;
    inputFor(groupId, row.itemId, row.locationId).supplies.push({
      supplyType: "Stock",
      supplyId: row.projectId,
      ownerProjectId: row.projectId,
      availableDate: args.today,
      quantity
    });
  }
  for (const [rows, supplyType] of [
    [args.purchaseOrderLines, "Purchase Order Line"],
    [args.productionLines, "Job"]
  ]) {
    for (const row of rows) {
      const quantity = Number(row.quantity) || 0;
      if (!row.id || !row.itemId || !row.locationId || quantity <= 0) continue;
      if (!args.groupSegments.has(row.segmentId)) continue;
      const supply = {
        supplyType,
        supplyId: row.id,
        ownerProjectId: row.ownerProjectId,
        availableDate: row.availableDate,
        quantity
      };
      inputFor(row.segmentId, row.itemId, row.locationId).supplies.push(supply);
    }
  }
  return [...inputs.values()];
}
function activeMethodIdByItem(activeMethods) {
  const methodIdByItem = /* @__PURE__ */ new Map();
  for (const m of activeMethods) {
    if (m.id && m.itemId) {
      methodIdByItem.set(m.itemId, m.id);
    }
  }
  return methodIdByItem;
}
function borrowPeriod(paybackDueDate, today, periods) {
  return findPeriod(
    paybackDueDate ? $fae977aafc393c5c$export$6b862160d295c8e(paybackDueDate) : today,
    today,
    periods
  );
}
function findPeriod(date, today, periods) {
  if (date.compare(today) < 0) {
    return periods[0];
  }
  return periods.find(
    (p) => p.startDate?.compare(date) <= 0 && p.endDate?.compare(date) >= 0
  );
}

// ../../carbon-org/carbon/packages/planning/src/simulator/scenario.ts
var SCENARIO_LOCATION = "plant";
var SCENARIO_COMPANY = "simulator";
var MANUAL_POLICY = {
  reorderingPolicy: "Manual Reorder",
  reorderPoint: 0,
  reorderQuantity: 0,
  minimumOrderQuantity: 0,
  maximumOrderQuantity: 0,
  orderMultiple: 0,
  lotSize: 0,
  maximumInventoryQuantity: 0,
  demandAccumulationPeriod: 1,
  demandAccumulationSafetyStock: 0
};
function scenarioItem(item) {
  return {
    name: item.id,
    replenishment: "Buy",
    leadTimeDays: 7,
    onHand: 0,
    scrapRate: 0,
    timeFenceDays: null,
    bom: [],
    routing: [],
    ...item,
    policy: { ...MANUAL_POLICY, ...item.policy }
  };
}
function emptyScenario(today, scenario = {}) {
  return {
    today,
    timeZone: "UTC",
    weeks: 8,
    rescheduleToleranceDays: 7,
    items: [],
    processes: [],
    workCenters: [],
    holidays: [],
    salesOrders: [],
    forecasts: [],
    purchaseOrders: [],
    jobs: [],
    people: [],
    assignments: [],
    absences: [],
    requiresStaffing: false,
    ...scenario
  };
}

// ../../carbon-org/carbon/packages/database/src/period.ts
function startOfPlanningWeek(date, startDay) {
  return $14e0f24ef4ac5c92$export$42c81a444fbfb5d4(date, "en-US", startDay === "Monday" ? "mon" : "sun");
}

// ../../carbon-org/carbon/packages/planning/src/mrp/planning-periods.ts
function planningWeeks(today, weekStartDay, weeks) {
  const periods = [];
  const start = startOfPlanningWeek(today, weekStartDay);
  const end = start.add({ weeks });
  let currentStart = start;
  while (currentStart.compare(end) < 0) {
    const periodEnd = currentStart.add({ days: 6 });
    periods.push({
      startDate: currentStart.toString(),
      endDate: periodEnd.toString()
    });
    currentStart = periodEnd.add({ days: 1 });
  }
  return periods;
}

// ../../carbon-org/carbon/packages/planning/src/simulator/to-mrp-inputs.ts
var locationId = SCENARIO_LOCATION;
var planningSegmentId = "";
function weekId(index) {
  return `week${index}`;
}
function scenarioWeeks(scenario) {
  const weeks = Math.max(1, Math.floor(Number(scenario.weeks)) || 1);
  return planningWeeks($fae977aafc393c5c$export$6b862160d295c8e(scenario.today), "Sunday", weeks).map(
    (week, index) => ({ id: weekId(index), ...week })
  );
}
function toMrpInputs(scenario) {
  const periods = scenarioWeeks(scenario);
  const itemById = new Map(scenario.items.map((item) => [item.id, item]));
  const leadTimeOf = (itemId) => itemById.get(itemId)?.leadTimeDays ?? DEFAULT_LEAD_TIME_DAYS;
  const purchaseOrderLines = scenario.purchaseOrders.map((line) => ({
    id: line.id,
    purchaseOrderId: line.id,
    itemId: line.itemId,
    locationId,
    planningSegmentId,
    status: "To Receive",
    quantityToReceive: line.quantity,
    promisedDate: null,
    dueDate: line.dueDate,
    orderDate: null,
    leadTime: leadTimeOf(line.itemId),
    supplierId: null
  }));
  const productionLines = scenario.jobs.map((job2) => ({
    id: job2.id,
    itemId: job2.itemId,
    locationId,
    planningSegmentId,
    quantityToReceive: job2.quantity,
    dueDate: job2.dueDate,
    deadlineType: job2.deadlineType,
    leadTime: leadTimeOf(job2.itemId)
  }));
  const jobMaterialLines = scenario.jobs.flatMap((job2) => {
    const made = itemById.get(job2.itemId);
    return (made?.bom ?? []).map((line) => ({
      jobId: job2.id,
      itemId: line.itemId,
      locationId,
      planningSegmentId,
      dueDate: job2.dueDate,
      leadTime: leadTimeOf(job2.itemId),
      quantityPerParent: line.quantity,
      quantityToIssue: line.quantity * (job2.quantity + (Number(job2.scrapQuantity) || 0))
    }));
  });
  const planningPolicies = scenario.items.map((item) => ({
    ...planningPolicyRowOf({
      ...item.policy,
      leadTime: item.leadTimeDays
    }),
    itemId: item.id,
    locationId,
    active: true,
    itemTrackingType: "Inventory",
    replenishmentSystem: item.replenishment,
    reorderingPolicy: item.policy.reorderingPolicy,
    planningTimeFenceDays: item.timeFenceDays
  }));
  return {
    companyId: SCENARIO_COMPANY,
    userId: SCENARIO_COMPANY,
    today: scenario.today,
    periods,
    locationIds: [locationId],
    consumptionWindow: { backwardPeriods: 4, forwardPeriods: 1 },
    salesOrderLines: scenario.salesOrders.map((line) => ({
      id: line.id,
      itemId: line.itemId,
      locationId,
      planningSegmentId,
      promisedDate: line.promisedDate,
      quantityToConsume: line.quantity,
      quantityToSend: line.quantity
    })),
    jobMaterialLines,
    productionLines,
    purchaseOrderLines,
    demandProjections: scenario.forecasts.filter((row) => row.week >= 0 && row.week < periods.length).map((row, index) => ({
      id: `forecast${index}`,
      itemId: row.itemId,
      locationId,
      periodId: weekId(row.week),
      forecastQuantity: row.quantity
    })),
    forecastExcluded: planningPolicies.filter(
      (policy) => !planDemandForecast(policy.reorderingPolicy)
    ),
    items: scenario.items.map((item) => ({
      id: item.id,
      replenishmentSystem: item.replenishment
    })),
    replenishments: scenario.items.map((item) => ({
      itemId: item.id,
      leadTime: item.leadTimeDays
    })),
    supersessions: [],
    onHand: scenario.items.map((item) => ({
      itemId: item.id,
      locationId,
      quantityOnHand: item.onHand
    })),
    activeMethods: scenario.items.filter((item) => item.replenishment === "Make").map((item) => ({ id: `method:${item.id}`, itemId: item.id })),
    materials: scenario.items.flatMap(
      (item) => item.replenishment === "Make" ? item.bom.map((line, index) => ({
        id: `material:${item.id}:${index}`,
        makeMethodId: `method:${item.id}`,
        materialMakeMethodId: null,
        itemId: line.itemId,
        quantity: line.quantity,
        methodType: "Pull from Inventory"
      })) : []
    ),
    existingDemandActuals: [],
    existingSupplyActuals: [],
    plannedOrderInputs: {
      planningPolicies,
      locationTimeFenceDays: /* @__PURE__ */ new Map(),
      scrapRateByItem: new Map(
        scenario.items.map((item) => [item.id, Number(item.scrapRate) || 0])
      ),
      preferredSupplierByItem: /* @__PURE__ */ new Map(),
      openSupplyOrders: buildOpenSupplyOrders({
        poLineRows: purchaseOrderLines,
        jobRows: productionLines,
        jobDetailsById: new Map(
          scenario.jobs.map((job2) => [job2.id, { status: "Ready" }])
        ),
        conversionFactorByLineId: /* @__PURE__ */ new Map(),
        todayDate: scenario.today
      }),
      existingPlannedOrders: [],
      toleranceDays: scenario.rescheduleToleranceDays
    }
  };
}

// ../../carbon-org/carbon/packages/planning/src/simulator/plan.ts
function planScenario(scenario) {
  const weeks = scenarioWeeks(scenario);
  const weekIndex = new Map(weeks.map((week, index) => [week.id, index]));
  const output = planCompany(toMrpInputs(scenario));
  const emptyRow = () => ({
    orderDemand: 0,
    forecastDemand: 0,
    dependentDemand: 0,
    openSupply: 0,
    plannedSupply: 0,
    projected: 0
  });
  const rowsByItem = new Map(
    scenario.items.map((item) => [item.id, weeks.map(emptyRow)])
  );
  const add = (itemId, periodId, field, quantity) => {
    const index = weekIndex.get(periodId);
    const row = index === void 0 ? void 0 : rowsByItem.get(itemId)?.[index];
    if (row) row[field] = round(row[field] + (Number(quantity) || 0), 4);
  };
  for (const row of output.demandActualUpserts) {
    add(row.itemId, row.periodId, "orderDemand", row.actualQuantity);
  }
  for (const row of output.demandForecastUpserts) {
    add(row.itemId, row.periodId, "dependentDemand", row.forecastQuantity);
  }
  const plansForecast = new Set(
    scenario.items.filter((item) => planDemandForecast(item.policy.reorderingPolicy)).map((item) => item.id)
  );
  for (const row of scenario.forecasts) {
    if (!plansForecast.has(row.itemId)) continue;
    add(row.itemId, weekId(row.week), "forecastDemand", row.quantity);
  }
  for (const row of output.consumptionUpdates) {
    if (!plansForecast.has(row.itemId)) continue;
    add(row.itemId, row.periodId, "forecastDemand", -row.consumedQuantity);
  }
  for (const row of output.supplyActualUpserts) {
    add(row.itemId, row.periodId, "openSupply", row.actualQuantity);
  }
  for (const order of output.plannedOrders) {
    add(order.itemId, order.periodId, "plannedSupply", order.quantity);
  }
  const { llc } = computeLowLevelCodes(
    new Map(
      scenario.items.filter((item) => item.replenishment === "Make").map((item) => [
        item.id,
        item.bom.filter((line) => Number(line.quantity) > 0).map((line) => ({
          itemId: line.itemId,
          quantity: Number(line.quantity),
          methodType: "Pull from Inventory"
        }))
      ])
    )
  );
  const items = scenario.items.map((item) => {
    const rows = rowsByItem.get(item.id) ?? [];
    let stock = Number(item.onHand) || 0;
    let firstShortWeek = null;
    rows.forEach((row, index) => {
      stock = round(
        stock + row.openSupply + row.plannedSupply - row.orderDemand - row.forecastDemand - row.dependentDemand,
        4
      );
      row.projected = stock;
      if (stock < 0 && firstShortWeek === null) firstShortWeek = index;
    });
    const key = itemLocationSegmentKey(item.id, SCENARIO_LOCATION);
    const candidateByKey = new Map(
      (output.newSupplyByRow.get(key) ?? []).map((candidate) => [
        candidate.plannedOrderKey,
        candidate
      ])
    );
    return {
      itemId: item.id,
      lowLevelCode: llc.get(item.id) ?? 0,
      rows,
      firstShortWeek,
      plannedOrders: output.plannedOrders.filter((order) => order.itemId === item.id).map((order) => ({
        id: order.naturalKey,
        itemId: order.itemId,
        type: order.orderType,
        quantity: order.quantity,
        scrapQuantity: order.scrapQuantity,
        releaseDate: order.releaseDate,
        dueDate: order.dueDate,
        week: weekIndex.get(order.periodId) ?? 0,
        isASAP: candidateByKey.get(order.naturalKey)?.isASAP ?? false,
        policyName: order.quantityTrace.policyName,
        triggerValues: order.quantityTrace.triggerValues
      })),
      messages: (output.documentChangeActionsByRow.get(key) ?? []).map(
        (action) => ({
          itemId: item.id,
          type: action.type,
          orderId: action.purchaseOrderLineId ?? action.jobId,
          quantity: action.suggestedQuantity,
          suggestedDate: action.suggestedDate,
          reason: action.reason
        })
      )
    };
  });
  return {
    weeks,
    items: items.sort((a, b) => a.lowLevelCode - b.lowLevelCode),
    cycleItemIds: [...output.cycleItemIds].sort()
  };
}

// ../../carbon-org/carbon/packages/planning/src/simulator/release.ts
var nextId = (prefix, taken) => {
  const ids = new Set(taken.map((row) => row.id));
  let n = taken.length + 1;
  while (ids.has(`${prefix}${n}`)) n++;
  return `${prefix}${n}`;
};
function releasePlannedOrder(scenario, order) {
  if (order.type === "Buy") {
    return {
      ...scenario,
      purchaseOrders: [
        ...scenario.purchaseOrders,
        {
          id: nextId("PO-", scenario.purchaseOrders),
          itemId: order.itemId,
          quantity: order.quantity,
          dueDate: order.dueDate
        }
      ]
    };
  }
  return {
    ...scenario,
    jobs: [
      ...scenario.jobs,
      {
        id: nextId("J-", scenario.jobs),
        itemId: order.itemId,
        quantity: order.quantity,
        scrapQuantity: order.scrapQuantity,
        dueDate: order.dueDate,
        deadlineType: "Hard Deadline",
        priority: 1
      }
    ]
  };
}

// ../../carbon-org/carbon/packages/planning/src/simulator/missions.ts
var MISSION_IDS = [
  "lead-time",
  "reorder-policies",
  "lot-sizing",
  "bom-explosion",
  "forecast-consumption",
  "expedite",
  "time-fence",
  "duration",
  "with-previous",
  "job-order",
  "calendars",
  "alternate-work-centers",
  "rush-order"
];
var TODAY = "2027-01-04";
var day = (offset) => $fae977aafc393c5c$export$6b862160d295c8e(TODAY).add({ days: offset }).toString();
var hours = (id, name, processId, laborTime, overrides = {}) => ({
  id,
  name,
  processId,
  order: "After Previous",
  setupTime: 0,
  setupUnit: "Total Hours",
  laborTime,
  laborUnit: "Total Hours",
  machineTime: 0,
  machineUnit: "Total Hours",
  ...overrides
});
var job = (id, itemId, overrides = {}) => ({
  id,
  itemId,
  quantity: 1,
  dueDate: null,
  deadlineType: "No Deadline",
  priority: 1,
  ...overrides
});
var center = (id, name) => ({
  id,
  name,
  alwaysOn: false,
  shifts: []
});
var shortItems = (plan) => plan.items.filter((item) => item.firstShortWeek !== null);
var lateOrders = (plan) => plan.items.flatMap((item) => item.plannedOrders).filter((o) => o.isASAP);
var names = (scenario, ids) => ids.map((id) => scenario.items.find((item) => item.id === id)?.name ?? id).join(", ");
function coveredOnTime({ scenario, plan }) {
  const short = shortItems(plan);
  if (short.length > 0) {
    return {
      met: false,
      status: `Stock runs short: ${names(
        scenario,
        short.map((item) => item.itemId)
      )}.`
    };
  }
  const late = lateOrders(plan);
  if (late.length > 0) {
    return {
      met: false,
      status: `A planned order should already have been released: ${names(
        scenario,
        [...new Set(late.map((order) => order.itemId))]
      )}.`
    };
  }
  return { met: true, status: "Every demand is covered and on time." };
}
function noLateJob({ schedule }) {
  const late = schedule.jobs.filter((scheduled) => scheduled.late);
  if (late.length > 0) {
    return {
      met: false,
      status: `Late: ${late.map((j) => `${j.jobId} ends ${j.projectedFinishDay}`).join(", ")}.`
    };
  }
  return { met: true, status: "Every job finishes on time." };
}
var editItem = (scenario, itemId, edit) => ({
  ...scenario,
  items: scenario.items.map((item) => item.id === itemId ? edit(item) : item)
});
var leadTime = {
  id: "lead-time",
  title: "Lead time decides when to order",
  view: "planning",
  concept: "MRP dates a planned order on the first day of the week its demand falls in, and releases it one lead time earlier. If that day is already past, the order is marked ASAP: it cannot arrive on time.",
  task: "A customer wants 20 wheels in three weeks, but the supplier takes four. Change what you can so that no planned order is ASAP.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "wheel",
        name: "Wheel",
        leadTimeDays: 28,
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "wheel", quantity: 20, promisedDate: day(21) }
    ]
  }),
  goal: coveredOnTime,
  answer: (scenario) => editItem(scenario, "wheel", (item) => ({ ...item, leadTimeDays: 14 })),
  answerNote: "A faster supplier: the lead time is now 14 days. Promising the order later works too."
};
var reorderPolicies = {
  id: "reorder-policies",
  title: "Four ways to reorder",
  view: "planning",
  concept: "Manual Reorder orders nothing. Demand-Based Reorder covers the demand of each accumulation window. Fixed Reorder Quantity repeats one quantity until stock is back at the reorder point. Maximum Quantity fills up to a maximum once stock is below the reorder point.",
  task: "Brake pads sell 10 a week and nobody reorders them. Pick a policy so that stock never runs short, with no more than three planned orders.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "pad",
        name: "Brake Pad",
        leadTimeDays: 3,
        onHand: 15
      })
    ],
    salesOrders: [1, 2, 3, 4, 5, 6].map((week) => ({
      id: `SO-${week}`,
      itemId: "pad",
      quantity: 10,
      promisedDate: day(week * 7 + 2)
    }))
  }),
  goal: (state) => {
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    const count = state.plan.items[0]?.plannedOrders.length ?? 0;
    return count <= 3 ? { met: true, status: `Covered with ${count} planned orders.` } : {
      met: false,
      status: `Covered, but with ${count} planned orders. Order less often.`
    };
  },
  answer: (scenario) => editItem(scenario, "pad", (item) => ({
    ...item,
    policy: {
      ...item.policy,
      reorderingPolicy: "Demand-Based Reorder",
      demandAccumulationPeriod: 3
    }
  })),
  answerNote: "Demand-Based Reorder with an accumulation period of 3 weeks: one order covers three weeks of demand."
};
var lotSizing = {
  id: "lot-sizing",
  title: "Minimum and multiple",
  view: "planning",
  concept: "MRP sizes an order to the shortfall, raises it to the minimum order quantity, then rounds it up to a whole multiple.",
  task: "The supplier sells chain in boxes of 25 and takes no order under 50. Make the planned order one the supplier accepts.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "chain",
        name: "Chain",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "chain", quantity: 60, promisedDate: day(30) }
    ]
  }),
  goal: (state) => {
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    const planned = state.plan.items[0]?.plannedOrders ?? [];
    const refused = planned.find(
      (order) => order.quantity < 50 || order.quantity % 25 !== 0
    );
    if (refused) {
      return {
        met: false,
        status: `The supplier refuses an order of ${refused.quantity}.`
      };
    }
    return planned.length > 0 ? { met: true, status: "The supplier accepts every planned order." } : { met: false, status: "Nothing is planned." };
  },
  answer: (scenario) => editItem(scenario, "chain", (item) => ({
    ...item,
    policy: { ...item.policy, minimumOrderQuantity: 50, orderMultiple: 25 }
  })),
  answerNote: "Minimum order quantity 50 and order multiple 25: the shortfall of 60 becomes an order of 75."
};
var bomExplosion = {
  id: "bom-explosion",
  title: "A bill of materials, level by level",
  view: "planning",
  concept: "MRP plans a parent first. Its planned Make order needs its components in the week it is released, so each level down is needed one lead time earlier than the level above.",
  task: "Ten bikes are promised. The bike is planned, but its wheels and frame are on Manual Reorder. Plan them, and make sure every order can still be released on time.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "bike",
        name: "Bike",
        replenishment: "Make",
        leadTimeDays: 7,
        policy: { reorderingPolicy: "Demand-Based Reorder" },
        bom: [
          { itemId: "wheel", quantity: 2 },
          { itemId: "frame", quantity: 1 }
        ]
      }),
      scenarioItem({ id: "wheel", name: "Wheel", leadTimeDays: 14 }),
      scenarioItem({ id: "frame", name: "Frame", leadTimeDays: 35 })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "bike", quantity: 10, promisedDate: day(37) }
    ]
  }),
  goal: coveredOnTime,
  answer: (scenario) => ({
    ...scenario,
    items: scenario.items.map(
      (item) => item.id === "bike" ? item : {
        ...item,
        leadTimeDays: Math.min(item.leadTimeDays, 21),
        policy: {
          ...item.policy,
          reorderingPolicy: "Demand-Based Reorder"
        }
      }
    )
  }),
  answerNote: "Wheels and frame are on Demand-Based Reorder. The frame is needed in the week the bike order is released, so its lead time had to come down to 21 days."
};
var forecastConsumption = {
  id: "forecast-consumption",
  title: "Orders consume the forecast",
  view: "planning",
  concept: "A forecast is demand until a real order replaces it. An order consumes the forecast of its own week first, then up to four weeks back, then one week forward. Only what is left of the forecast is planned.",
  task: "You forecast 20 saddles a week for weeks 2 to 5. An order for 30 is booked for week 10, too far away to touch the forecast, so MRP plans both: 110 in all. The customer is one you forecast. Move the order to where it consumes the forecast, so that total demand is 80.",
  scenario: emptyScenario(TODAY, {
    weeks: 12,
    items: [
      scenarioItem({
        id: "saddle",
        name: "Saddle",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    forecasts: [2, 3, 4, 5].map((week) => ({
      itemId: "saddle",
      week,
      quantity: 20
    })),
    salesOrders: [
      { id: "SO-1", itemId: "saddle", quantity: 30, promisedDate: day(70) }
    ]
  }),
  goal: ({ plan }) => {
    const total = (plan.items[0]?.rows ?? []).reduce(
      (sum, row) => sum + row.orderDemand + row.forecastDemand,
      0
    );
    return total === 80 ? { met: true, status: "The order replaced 30 of the forecast." } : { met: false, status: `Total demand is ${total}, not 80.` };
  },
  answer: (scenario) => ({
    ...scenario,
    salesOrders: scenario.salesOrders.map((line) => ({
      ...line,
      promisedDate: day(23)
    }))
  }),
  answerNote: "The order is now promised in week 3. It consumes 20 from week 3 and 10 from week 2."
};
var expedite = {
  id: "expedite",
  title: "Expedite and defer",
  view: "planning",
  concept: "MRP does not move an open order. It plans as if you will, and tells you: Expedite when an order lands after it is needed, Defer when it lands too early, Cancel when nothing needs it.",
  task: "A purchase order for 40 tyres is due in week 6, but the tyres are needed in week 3. Act on the message so that stock never runs short and no message is left.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "tyre",
        name: "Tyre",
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "tyre", quantity: 40, promisedDate: day(23) }
    ],
    purchaseOrders: [
      { id: "PO-1", itemId: "tyre", quantity: 40, dueDate: day(44) }
    ]
  }),
  goal: (state) => {
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    const messages = state.plan.items.flatMap((item) => item.messages);
    return messages.length === 0 ? { met: true, status: "The open order lands when it is needed." } : {
      met: false,
      status: `MRP still asks: ${messages.map((m) => m.type).join(", ")}.`
    };
  },
  answer: (scenario) => ({
    ...scenario,
    purchaseOrders: scenario.purchaseOrders.map((line) => ({
      ...line,
      dueDate: day(20)
    }))
  }),
  answerNote: "The purchase order is now due at the start of week 3."
};
var timeFence = {
  id: "time-fence",
  title: "The planning time fence",
  view: "planning",
  concept: "Inside the time fence the plan is frozen: MRP releases no new order there. An order needed sooner is placed at the end of the fence, and MRP shows the date it was really needed.",
  task: "The shop cannot react to anything in the next two weeks. Stop MRP from releasing a new order inside them.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "grip",
        name: "Grip",
        leadTimeDays: 0,
        policy: { reorderingPolicy: "Demand-Based Reorder" }
      })
    ],
    salesOrders: [
      { id: "SO-1", itemId: "grip", quantity: 12, promisedDate: day(8) }
    ]
  }),
  goal: ({ scenario, plan }) => {
    const fence = day(14);
    const planned = plan.items.flatMap((item) => item.plannedOrders);
    if (planned.length === 0)
      return { met: false, status: "Nothing is planned." };
    const inside = planned.find((order) => order.releaseDate < fence);
    if (inside) {
      return {
        met: false,
        status: `An order is released on ${inside.releaseDate}, inside the two weeks.`
      };
    }
    const fenced = scenario.items.every(
      (item) => (item.timeFenceDays ?? 0) >= 14
    );
    return fenced ? { met: true, status: "No new order is released inside the fence." } : { met: false, status: "Use the time fence, not the dates." };
  },
  answer: (scenario) => editItem(scenario, "grip", (item) => ({ ...item, timeFenceDays: 14 })),
  answerNote: "The item's planning time fence is 14 days. The order moved to the end of the fence, so stock runs short until then: a fence trades reaction for stability."
};
var duration = {
  id: "duration",
  title: "How long an operation takes",
  view: "scheduling",
  concept: "An operation takes its setup plus the longer of its labor and machine time. Time per piece is multiplied by the job quantity; setup is not.",
  task: "Twenty hubs must be turned today, but the job ends tomorrow. Shorten the right time so that it finishes today.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "hub",
        name: "Hub",
        replenishment: "Make",
        routing: [
          hours("turn", "Turn", "lathe", 20, {
            setupTime: 1,
            laborUnit: "Minutes/Piece",
            machineTime: 30,
            machineUnit: "Minutes/Piece"
          })
        ]
      })
    ],
    processes: [{ id: "lathe", name: "Turning", workCenterIds: ["lathe-1"] }],
    workCenters: [center("lathe-1", "Lathe 1")],
    jobs: [
      job("J-1", "hub", {
        quantity: 20,
        deadlineType: "Hard Deadline",
        dueDate: TODAY
      })
    ]
  }),
  goal: noLateJob,
  answer: (scenario) => editItem(scenario, "hub", (item) => ({
    ...item,
    routing: item.routing.map((step) => ({ ...step, machineTime: 20 }))
  })),
  answerNote: "Machine time is now 20 minutes a piece. Labor was already 20, so cutting labor alone would have changed nothing: the longer of the two counts."
};
var withPrevious = {
  id: "with-previous",
  title: "After Previous and With Previous",
  view: "scheduling",
  concept: "An operation set to After Previous waits for the one before it. One set to With Previous runs alongside it, and the next operation waits for both.",
  task: "A frame is cut, drilled, then painted: 12 hours in a row, so it ends tomorrow. Cutting and drilling use different machines. Finish the frame today.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "frame",
        name: "Frame",
        replenishment: "Make",
        routing: [
          hours("cut", "Cut", "saw", 4),
          hours("drill", "Drill", "drill", 4),
          hours("paint", "Paint", "paint", 4)
        ]
      })
    ],
    processes: [
      { id: "saw", name: "Sawing", workCenterIds: ["saw-1"] },
      { id: "drill", name: "Drilling", workCenterIds: ["drill-1"] },
      { id: "paint", name: "Painting", workCenterIds: ["paint-1"] }
    ],
    workCenters: [
      center("saw-1", "Saw"),
      center("drill-1", "Drill"),
      center("paint-1", "Paint Booth")
    ],
    jobs: [
      job("J-1", "frame", { deadlineType: "Hard Deadline", dueDate: TODAY })
    ]
  }),
  goal: noLateJob,
  answer: (scenario) => editItem(scenario, "frame", (item) => ({
    ...item,
    routing: item.routing.map(
      (step) => step.id === "drill" ? { ...step, order: "With Previous" } : step
    )
  })),
  answerNote: "Drill is now With Previous, so it runs while the frame is cut. Paint starts when both are done."
};
var jobOrderMission = {
  id: "job-order",
  title: "Which job goes first",
  view: "scheduling",
  concept: "A work center runs one operation at a time. Jobs claim it in this order: deadline type (ASAP, Hard, Soft, None), then the earlier due date, then the lower priority number, then the older job.",
  task: "Two jobs need the saw for a day each and both are due tomorrow. J-2 is for your biggest customer and must finish today. Keep both on time.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "rail",
        name: "Rail",
        replenishment: "Make",
        routing: [hours("cut", "Cut", "saw", 8)]
      })
    ],
    processes: [{ id: "saw", name: "Sawing", workCenterIds: ["saw-1"] }],
    workCenters: [center("saw-1", "Saw")],
    jobs: [
      job("J-1", "rail", { deadlineType: "Hard Deadline", dueDate: day(1) }),
      job("J-2", "rail", { deadlineType: "Hard Deadline", dueDate: day(1) })
    ]
  }),
  goal: (state) => {
    const onTime = noLateJob(state);
    if (!onTime.met) return onTime;
    const second = state.schedule.jobs.find((j) => j.jobId === "J-2");
    return second?.projectedFinishDay === TODAY ? { met: true, status: "J-2 finishes today and J-1 is still on time." } : {
      met: false,
      status: `J-2 ends ${second?.projectedFinishDay ?? "never"}, not today.`
    };
  },
  answer: (scenario) => ({
    ...scenario,
    jobs: scenario.jobs.map((j) => j.id === "J-2" ? { ...j, priority: 0 } : j)
  }),
  answerNote: "J-2 has priority 0. Deadline type and due date were equal, so priority decided."
};
var calendars = {
  id: "calendars",
  title: "Shifts and holidays",
  view: "scheduling",
  concept: "Work is placed only in a work center's open hours: its own shifts, else Monday to Friday, 08:00 to 16:00. A holiday closes it for the day. A work center that is always on runs through nights and holidays.",
  task: "A 20-hour job on the press is due on Wednesday, and Tuesday is a holiday. The press can run unattended. Finish on time.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "crank",
        name: "Crank",
        replenishment: "Make",
        routing: [hours("press", "Press", "press", 20)]
      })
    ],
    processes: [{ id: "press", name: "Pressing", workCenterIds: ["press-1"] }],
    workCenters: [center("press-1", "Press")],
    holidays: [day(1)],
    jobs: [
      job("J-1", "crank", { deadlineType: "Hard Deadline", dueDate: day(2) })
    ]
  }),
  goal: noLateJob,
  answer: (scenario) => ({
    ...scenario,
    workCenters: scenario.workCenters.map((workCenter) => ({
      ...workCenter,
      alwaysOn: true
    }))
  }),
  answerNote: "The press is always on, so it runs through the night and the holiday. A longer shift works too."
};
var alternates = {
  id: "alternate-work-centers",
  title: "More than one work center",
  view: "scheduling",
  concept: "A process can run on any of its work centers. The scheduler gives each operation to the one that finishes it first, so work spreads across them.",
  task: "Three milling jobs of a day each are due tomorrow, and they queue on Mill 1. Mill 2 stands idle because the process does not list it. Put it to work.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "plate",
        name: "Plate",
        replenishment: "Make",
        routing: [hours("mill", "Mill", "mill", 8)]
      })
    ],
    processes: [{ id: "mill", name: "Milling", workCenterIds: ["mill-1"] }],
    workCenters: [center("mill-1", "Mill 1"), center("mill-2", "Mill 2")],
    jobs: ["J-1", "J-2", "J-3"].map(
      (id) => job(id, "plate", { deadlineType: "Hard Deadline", dueDate: day(1) })
    )
  }),
  goal: noLateJob,
  answer: (scenario) => ({
    ...scenario,
    processes: scenario.processes.map((process) => ({
      ...process,
      workCenterIds: ["mill-1", "mill-2"]
    }))
  }),
  answerNote: "Milling now lists Mill 1 and Mill 2."
};
var rushOrder = {
  id: "rush-order",
  title: "From plan to shop floor",
  view: "both",
  concept: "MRP only suggests. A planned Make order becomes a job when you release it, and only a job is scheduled. The schedule then tells you whether the shop can finish it by the date MRP assumed.",
  task: "Six trailers are promised in two weeks. Release the planned order, then make sure its job finishes on time: the welder is busy with a rack job marked ASAP, which nobody is waiting for.",
  scenario: emptyScenario(TODAY, {
    items: [
      scenarioItem({
        id: "trailer",
        name: "Trailer",
        replenishment: "Make",
        leadTimeDays: 5,
        policy: { reorderingPolicy: "Demand-Based Reorder" },
        routing: [
          hours("weld", "Weld", "weld", 4, { laborUnit: "Hours/Piece" }),
          hours("fit", "Fit Out", "assembly", 2, { laborUnit: "Hours/Piece" })
        ]
      }),
      scenarioItem({
        id: "rack",
        name: "Rack",
        replenishment: "Make",
        routing: [hours("weld", "Weld", "weld", 80)]
      })
    ],
    processes: [
      { id: "weld", name: "Welding", workCenterIds: ["weld-1"] },
      { id: "assembly", name: "Assembly", workCenterIds: ["bench-1"] }
    ],
    workCenters: [center("weld-1", "Welder"), center("bench-1", "Bench")],
    salesOrders: [
      { id: "SO-1", itemId: "trailer", quantity: 6, promisedDate: day(14) }
    ],
    jobs: [job("J-1", "rack", { deadlineType: "ASAP" })]
  }),
  goal: (state) => {
    const trailerJobs = state.scenario.jobs.filter(
      (j) => j.itemId === "trailer"
    );
    if (trailerJobs.length === 0) {
      return { met: false, status: "The trailer order is still only planned." };
    }
    const covered = coveredOnTime(state);
    if (!covered.met) return covered;
    return noLateJob(state);
  },
  answer: (scenario) => {
    const order = planScenario(scenario).items.find((item) => item.itemId === "trailer")?.plannedOrders.at(0);
    const released = order ? releasePlannedOrder(scenario, order) : scenario;
    return {
      ...released,
      jobs: released.jobs.map(
        (j) => j.itemId === "rack" ? { ...j, deadlineType: "No Deadline" } : j
      )
    };
  },
  answerNote: "The planned order is released as a job. The rack job was ASAP, which outranks every deadline, so it is now No Deadline and the trailers weld first."
};
var all = [
  leadTime,
  reorderPolicies,
  lotSizing,
  bomExplosion,
  forecastConsumption,
  expedite,
  timeFence,
  duration,
  withPrevious,
  jobOrderMission,
  calendars,
  alternates,
  rushOrder
];
var missions = MISSION_IDS.flatMap(
  (id) => all.find((mission) => mission.id === id) ?? []
);
function findMission(id) {
  return missions.find((mission) => mission.id === id);
}
var sandboxScenario = emptyScenario(TODAY, {
  items: [
    scenarioItem({
      id: "bike",
      name: "Bike",
      replenishment: "Make",
      leadTimeDays: 7,
      onHand: 2,
      policy: { reorderingPolicy: "Demand-Based Reorder" },
      bom: [
        { itemId: "frame", quantity: 1 },
        { itemId: "wheel", quantity: 2 }
      ],
      routing: [
        hours("assemble", "Assemble", "assembly", 90, {
          laborUnit: "Minutes/Piece"
        }),
        hours("test", "Test", "assembly", 15, { laborUnit: "Minutes/Piece" })
      ]
    }),
    scenarioItem({
      id: "frame",
      name: "Frame",
      replenishment: "Make",
      leadTimeDays: 7,
      onHand: 4,
      scrapRate: 0.05,
      policy: {
        reorderingPolicy: "Demand-Based Reorder",
        demandAccumulationPeriod: 2
      },
      bom: [{ itemId: "tube", quantity: 3 }],
      routing: [
        hours("cut", "Cut", "saw", 10, {
          setupTime: 0.5,
          laborUnit: "Minutes/Piece"
        }),
        hours("weld", "Weld", "weld", 45, { laborUnit: "Minutes/Piece" }),
        hours("paint", "Paint", "paint", 20, {
          setupTime: 1,
          laborUnit: "Minutes/Piece",
          machineTime: 40,
          machineUnit: "Minutes/Piece"
        })
      ]
    }),
    scenarioItem({
      id: "wheel",
      name: "Wheel",
      leadTimeDays: 14,
      onHand: 10,
      policy: {
        reorderingPolicy: "Fixed Reorder Quantity",
        reorderPoint: 10,
        reorderQuantity: 40
      }
    }),
    scenarioItem({
      id: "tube",
      name: "Steel Tube",
      leadTimeDays: 10,
      onHand: 30,
      policy: {
        reorderingPolicy: "Maximum Quantity",
        reorderPoint: 20,
        maximumInventoryQuantity: 120,
        orderMultiple: 10
      }
    })
  ],
  processes: [
    { id: "saw", name: "Sawing", workCenterIds: ["saw-1"] },
    { id: "weld", name: "Welding", workCenterIds: ["weld-1", "weld-2"] },
    { id: "paint", name: "Painting", workCenterIds: ["paint-1"] },
    { id: "assembly", name: "Assembly", workCenterIds: ["bench-1"] }
  ],
  workCenters: [
    center("saw-1", "Saw"),
    center("weld-1", "Welder 1"),
    center("weld-2", "Welder 2"),
    center("paint-1", "Paint Booth"),
    center("bench-1", "Bench")
  ],
  salesOrders: [
    { id: "SO-1", itemId: "bike", quantity: 8, promisedDate: day(16) },
    { id: "SO-2", itemId: "bike", quantity: 12, promisedDate: day(37) }
  ],
  forecasts: [3, 4, 5, 6].map((week) => ({
    itemId: "bike",
    week,
    quantity: 5
  })),
  purchaseOrders: [
    { id: "PO-1", itemId: "wheel", quantity: 40, dueDate: day(30) }
  ],
  jobs: [
    job("J-1", "frame", {
      quantity: 6,
      deadlineType: "Hard Deadline",
      dueDate: day(4)
    }),
    job("J-2", "bike", {
      quantity: 4,
      deadlineType: "Soft Deadline",
      dueDate: day(9)
    })
  ]
});

// ../../carbon-org/carbon/packages/planning/src/scheduling/apply-work-center-selections.ts
function hasPreassignedWorkCenter(workCenterId) {
  return workCenterId != null && workCenterId !== "";
}
function isOperationStarted(op) {
  return op.status === "In Progress" || op.status === "Paused" || (op.quantityComplete ?? 0) > 0;
}
function startedOperationWorkCenter(op, validHere) {
  if (!op.processId || !isOperationStarted(op)) return null;
  return op.workCenterId && validHere.has(op.workCenterId) ? op.workCenterId : null;
}
function applyWorkCenterSelections(operations, selections, timeZone = "UTC") {
  const result = /* @__PURE__ */ new Map();
  for (const [opId, op] of operations) {
    const selection = selections.get(opId);
    if (!selection) {
      result.set(opId, op);
      continue;
    }
    const updated = { ...op };
    const placed = Boolean(selection.placedStart && selection.placedEnd);
    if (selection.workCenterId && (!hasPreassignedWorkCenter(op.workCenterId) || placed)) {
      updated.workCenterId = selection.workCenterId;
    }
    if (selection.placedStart && selection.placedEnd) {
      const pinnedOutside = op.manuallyScheduled && op.operationType === "Outside Processing";
      updated.startDate = pinnedOutside ? op.startDate : businessDay(selection.placedStart, timeZone);
      updated.projectedCompletionAt = selection.placedEnd;
      updated.hasConflict = false;
      updated.conflictReason = null;
    }
    if (selection.conflict) {
      updated.hasConflict = true;
      updated.conflictReason = selection.conflict;
    }
    result.set(opId, updated);
  }
  return result;
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/duration-calculator.ts
var HOURS_PER_WORKDAY = 8;
function convertToHours(time, unit, quantity) {
  if (!time || !unit) return 0;
  switch (unit) {
    case "Total Hours":
      return time;
    case "Total Minutes":
      return time / 60;
    case "Hours/Piece":
      return time * quantity;
    case "Hours/100 Pieces":
      return time / 100 * quantity;
    case "Hours/1000 Pieces":
      return time / 1e3 * quantity;
    case "Minutes/Piece":
      return time * quantity / 60;
    case "Minutes/100 Pieces":
      return time / 100 * quantity / 60;
    case "Minutes/1000 Pieces":
      return time / 1e3 * quantity / 60;
    case "Pieces/Hour":
      return time > 0 ? quantity / time : 0;
    case "Pieces/Minute":
      return time > 0 ? quantity / (time * 60) : 0;
    case "Seconds/Piece":
      return time * quantity / 3600;
    default:
      return 0;
  }
}
function calculateDurationHours(operation) {
  return calculateDurationBreakdown(operation).totalHours;
}
function calculateDurationDays(operation, hoursPerDay = HOURS_PER_WORKDAY) {
  const hours2 = calculateDurationHours(operation);
  return Math.max(Math.ceil(hours2 / hoursPerDay), 1);
}
function calculateDurationBreakdown(operation) {
  const quantity = operation.operationQuantity || 1;
  const setupHours = convertToHours(
    operation.setupTime,
    operation.setupUnit,
    quantity
  );
  const laborHours = convertToHours(
    operation.laborTime,
    operation.laborUnit,
    quantity
  );
  const machineHours = convertToHours(
    operation.machineTime,
    operation.machineUnit,
    quantity
  );
  const totalHours = setupHours + Math.max(laborHours, machineHours);
  return {
    setupHours,
    laborHours,
    machineHours,
    totalHours
  };
}
function remainingFractions(op, hasProductionEvent) {
  const complete = op.quantityComplete ?? 0;
  const total = Math.max(op.operationQuantity ?? 1, 1);
  const work = Math.min(Math.max(1 - complete / total, 0), 1);
  const setup = hasProductionEvent ? 0 : 1;
  return { setup, work };
}
function remainingWorkHours(op, hasProductionEvent) {
  const { setup, work } = remainingFractions(op, hasProductionEvent);
  const breakdown = calculateDurationBreakdown(op);
  const setupHours = breakdown.setupHours * setup;
  const laborHours = breakdown.laborHours * work;
  const machineHours = breakdown.machineHours * work;
  const durationHours = setupHours + Math.max(laborHours, machineHours);
  return {
    setupHours,
    laborHours,
    machineHours,
    durationHours,
    attendedHours: Math.min(setupHours + laborHours, durationHours)
  };
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/date-calculator.ts
function buildScheduledOperations(operations) {
  const scheduled = /* @__PURE__ */ new Map();
  for (const op of operations) {
    if (!op.id) continue;
    const durationDays = calculateDurationDays(op);
    const durationHours = calculateDurationHours(op);
    const pinned = !!op.manuallyScheduled;
    const pinnedOutside = pinned && op.operationType === "Outside Processing";
    scheduled.set(op.id, {
      ...op,
      id: op.id,
      // toIsoDate: pg DATE columns arrive as JS Date objects — every consumer
      // (need-by pin passthrough, diff-write compare) expects "YYYY-MM-DD".
      startDate: pinnedOutside ? toIsoDate(op.startDate) : null,
      dueDate: pinned ? toIsoDate(op.dueDate) : null,
      projectedCompletionAt: null,
      priority: op.priority ?? 99,
      durationHours,
      durationDays,
      hasConflict: false,
      conflictReason: null
    });
  }
  return scheduled;
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/dependency-manager.ts
var DependencyGraphImpl = class {
  nodes = /* @__PURE__ */ new Map();
  constructor(operations = [], dependencies = []) {
    this.initializeFromOperations(operations, dependencies);
  }
  /**
   * Initialize the graph from operations and dependencies
   */
  initializeFromOperations(operations, dependencies) {
    for (const op of operations) {
      if (op.id) {
        this.nodes.set(op.id, {
          operationId: op.id,
          dependsOn: [],
          requiredBy: []
        });
      }
    }
    for (const dep of dependencies) {
      this.addDependency(dep.operationId, dep.dependsOnId);
    }
  }
  /**
   * Get operations that this operation depends on
   */
  getDependencies(operationId) {
    return this.nodes.get(operationId)?.dependsOn || [];
  }
  /**
   * Get operations that depend on this operation
   */
  getDependents(operationId) {
    return this.nodes.get(operationId)?.requiredBy || [];
  }
  /**
   * Add a dependency relationship
   */
  addDependency(operationId, dependsOnId) {
    const opNode = this.nodes.get(operationId);
    const depNode = this.nodes.get(dependsOnId);
    if (opNode && !opNode.dependsOn.includes(dependsOnId)) {
      opNode.dependsOn.push(dependsOnId);
    }
    if (depNode && !depNode.requiredBy.includes(operationId)) {
      depNode.requiredBy.push(operationId);
    }
  }
  /**
   * Perform topological sort on the operations
   * @param direction "forward" starts with operations that have no dependencies (roots)
   *                  "reverse" starts with operations that have no dependents (leaves)
   */
  topologicalSort(direction) {
    const inDegree = /* @__PURE__ */ new Map();
    const queue = [];
    const result = [];
    for (const [opId, node] of this.nodes) {
      const deps = direction === "forward" ? node.dependsOn : node.requiredBy;
      inDegree.set(opId, deps.length);
      if (deps.length === 0) {
        queue.push(opId);
      }
    }
    while (queue.length > 0) {
      const opId = queue.shift();
      result.push(opId);
      const node = this.nodes.get(opId);
      if (!node) continue;
      const neighbors = direction === "forward" ? node.requiredBy : node.dependsOn;
      for (const neighborId of neighbors) {
        const degree = inDegree.get(neighborId) - 1;
        inDegree.set(neighborId, degree);
        if (degree === 0) {
          queue.push(neighborId);
        }
      }
    }
    return result;
  }
};
function buildOperationDependencies(operations) {
  const dependencies = /* @__PURE__ */ new Map();
  for (const op of operations) {
    if (op.id) {
      dependencies.set(op.id, /* @__PURE__ */ new Set());
    }
  }
  const sorted = [...operations].sort(
    (a, b) => (a.order ?? 0) - (b.order ?? 0)
  );
  const adjustedOrders = /* @__PURE__ */ new Map();
  for (let i = 0; i < sorted.length; i++) {
    const op = sorted[i];
    if (!op.id) continue;
    if (op.operationOrder === "With Previous" && i > 0) {
      let adjustedOrder = i;
      for (let j = i - 1; j >= 0; j--) {
        if (sorted[j].operationOrder !== "With Previous") {
          adjustedOrder = j + 1;
          break;
        }
        if (j === 0) {
          adjustedOrder = 1;
        }
      }
      adjustedOrders.set(op.id, adjustedOrder);
    } else {
      adjustedOrders.set(op.id, i + 1);
    }
  }
  const operationsByOrder = /* @__PURE__ */ new Map();
  for (const [opId, order] of adjustedOrders) {
    if (!operationsByOrder.has(order)) {
      operationsByOrder.set(order, []);
    }
    operationsByOrder.get(order).push(opId);
  }
  const orderKeys = [...operationsByOrder.keys()].sort((a, b) => a - b);
  for (let i = 1; i < orderKeys.length; i++) {
    const currentOrderOps = operationsByOrder.get(orderKeys[i]);
    const previousOrderOps = operationsByOrder.get(orderKeys[i - 1]);
    for (const opId of currentOrderOps) {
      const deps = dependencies.get(opId);
      if (deps) {
        for (const prevOpId of previousOrderOps) {
          deps.add(prevOpId);
        }
      }
    }
  }
  return dependencies;
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/priority-calculator.ts
var DEADLINE_PRIORITY = {
  ASAP: 0,
  "Hard Deadline": 1,
  "Soft Deadline": 2,
  "No Deadline": 3
};
function committedDueDate(job2) {
  return job2.deadlineType === "Hard Deadline" || job2.deadlineType === "Soft Deadline" ? job2.dueDate ?? null : null;
}
function getDeadlinePriority(deadlineType) {
  return DEADLINE_PRIORITY[deadlineType || "No Deadline"] ?? 3;
}
var NO_START_DATE = "~";
function sortOperationsByPriority(operations) {
  const queue = operations.map((operation) => ({
    operation,
    startDate: operation.startDate ? toIsoDate(operation.startDate) : NO_START_DATE,
    jobPriority: operation.jobPriority ?? 0,
    deadline: getDeadlinePriority(operation.deadlineType),
    finish: operation.projectedCompletionAt ? toInstantMs(operation.projectedCompletionAt) : Number.POSITIVE_INFINITY
  }));
  queue.sort((a, b) => {
    if (a.startDate !== b.startDate) return a.startDate < b.startDate ? -1 : 1;
    if (a.jobPriority !== b.jobPriority) return a.jobPriority - b.jobPriority;
    if (a.deadline !== b.deadline) return a.deadline - b.deadline;
    if (a.finish !== b.finish) return a.finish < b.finish ? -1 : 1;
    return a.operation.id < b.operation.id ? -1 : a.operation.id > b.operation.id ? 1 : 0;
  });
  return queue.map(({ operation }) => operation);
}
function assignSequentialPriorities(sortedOperations) {
  const priorities = /* @__PURE__ */ new Map();
  sortedOperations.forEach((op, index) => {
    priorities.set(op.id, index + 1);
  });
  return priorities;
}
function groupOperationsByWorkCenter(operations) {
  const groups = /* @__PURE__ */ new Map();
  for (const op of operations) {
    const wcId = op.workCenterId;
    if (!groups.has(wcId)) {
      groups.set(wcId, []);
    }
    groups.get(wcId).push(op);
  }
  return groups;
}
function calculatePrioritiesByWorkCenter(operations) {
  const allPriorities = /* @__PURE__ */ new Map();
  const byWorkCenter = groupOperationsByWorkCenter(
    operations.filter((op) => op.operationType !== "Outside Processing")
  );
  for (const [, wcOperations] of byWorkCenter) {
    const sorted = sortOperationsByPriority(wcOperations);
    const priorities = assignSequentialPriorities(sorted);
    for (const [opId, priority] of priorities) {
      allPriorities.set(opId, priority);
    }
  }
  return allPriorities;
}
function toOperationWithJobInfo(operation, jobPriority, jobDeadlineType) {
  return {
    id: operation.id,
    startDate: operation.startDate,
    deadlineType: operation.deadlineType ?? jobDeadlineType,
    jobPriority,
    workCenterId: operation.workCenterId ?? null,
    projectedCompletionAt: operation.projectedCompletionAt ?? null,
    operationType: operation.operationType ?? null
  };
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/job-order.ts
var deadlineRank = (deadlineType) => DEADLINE_PRIORITY[deadlineType ?? "No Deadline"] ?? 3;
var asMs = (value) => value == null ? null : toInstantMs(value);
function jobOrder(a, b) {
  const dr = deadlineRank(a.deadlineType) - deadlineRank(b.deadlineType);
  if (dr !== 0) return { order: dr, rule: "deadlineType" };
  const ad = asMs(a.dueDate);
  const bd = asMs(b.dueDate);
  if (ad !== null && bd !== null) {
    if (ad !== bd) return { order: ad - bd, rule: "dueDate" };
  } else if (ad !== null) {
    return { order: -1, rule: "dueDate" };
  } else if (bd !== null) {
    return { order: 1, rule: "dueDate" };
  }
  const ap = a.priority ?? 0;
  const bp = b.priority ?? 0;
  if (ap !== bp) return { order: ap - bp, rule: "priority" };
  const ac = asMs(a.createdAt) ?? 0;
  const bc = asMs(b.createdAt) ?? 0;
  if (ac !== bc) return { order: ac - bc, rule: "createdAt" };
  if (a.id === b.id) return { order: 0, rule: null };
  return { order: a.id < b.id ? -1 : 1, rule: "id" };
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/calendar-utils.ts
var STOCK_WEEK_SHIFTS = [1, 2, 3, 4, 5].map(
  (dayOfWeek) => ({ dayOfWeek, startTime: "08:00", endTime: "16:00" })
);
function shiftTimeToDate(day2, time, timezone) {
  const [h, m, s] = time.split(":").map((v) => Number(v));
  return $11d87f3f76e88657$export$84c95a83c799e074(
    new $35ea8db9cb2ccb90$export$ca871e8dbb80966f(day2.year, day2.month, day2.day, h ?? 0, m ?? 0, s ?? 0),
    timezone
  ).toDate().getTime();
}
function shiftTimeOn(day2, nextDay, time, timezone) {
  const [h = 0, m = 0, s = 0] = time.split(":").map((v) => Number(v));
  if (h >= 24) {
    return shiftTimeOn(nextDay, nextDay, `${h - 24}:${m}:${s}`, timezone);
  }
  if (day2.end - day2.start !== DAY_MS) {
    return shiftTimeToDate($fae977aafc393c5c$export$6b862160d295c8e(day2.dateKey), time, timezone);
  }
  return day2.start + h * HOUR_MS + m * MINUTE_MS + s * SECOND_MS;
}
function clip(start, end, rangeStart, rangeEnd) {
  const s = Math.max(start, rangeStart);
  const e = Math.min(end, rangeEnd);
  return e > s ? { start: s, end: e } : null;
}
function mergeIntervals(intervals, { keepShifts = false } = {}) {
  const sorted = [...intervals].sort((a, b) => a.start - b.start);
  const result = [];
  for (const i of sorted) {
    const prev = result[result.length - 1];
    if (keepShifts) {
      const start = prev ? Math.max(i.start, prev.end) : i.start;
      if (i.end > start) result.push({ start, end: i.end });
    } else if (prev && i.start <= prev.end) {
      if (i.end > prev.end) {
        prev.end = i.end;
      }
    } else {
      result.push({ start: i.start, end: i.end });
    }
  }
  return result;
}
function expandCalendar(shifts, rangeStart, rangeEnd, timezone = "UTC", options = {}) {
  if (rangeEnd <= rangeStart) {
    return [];
  }
  if (shifts.length === 0) {
    return [{ start: rangeStart, end: rangeEnd }];
  }
  const intervals = [];
  let day2 = localDayOf(localDayOf(rangeStart, timezone).start - 1, timezone);
  while (day2.start < rangeEnd) {
    const nextDay = localDayOf(day2.end, timezone);
    for (const shift2 of shifts) {
      if (shift2.dayOfWeek !== day2.weekday) continue;
      const start = shiftTimeOn(day2, nextDay, shift2.startTime, timezone);
      let end = shiftTimeOn(day2, nextDay, shift2.endTime, timezone);
      if (end <= start) {
        const dayAfter = localDayOf(nextDay.end, timezone);
        end = shiftTimeOn(nextDay, dayAfter, shift2.endTime, timezone);
      }
      const clipped = clip(start, end, rangeStart, rangeEnd);
      if (clipped) {
        intervals.push(clipped);
      }
    }
    day2 = nextDay;
  }
  return mergeIntervals(intervals, options);
}
function unionWindows(windowLists) {
  const intervals = [];
  for (const list of windowLists) {
    for (const w of list) {
      intervals.push({ start: w.start, end: w.end });
    }
  }
  return mergeIntervals(intervals);
}
function intersectWindows(a, b) {
  const result = [];
  let i = 0;
  let j = 0;
  while (i < a.length && j < b.length) {
    const ai = a[i];
    const bj = b[j];
    const start = Math.max(ai.start, bj.start);
    const end = Math.min(ai.end, bj.end);
    if (end > start) {
      result.push({ start, end });
    }
    if (ai.end < bj.end) {
      i++;
    } else {
      j++;
    }
  }
  return result;
}
function addWorkingTime(from, durationMs, windows) {
  if (durationMs <= 0) {
    return from;
  }
  let remaining = durationMs;
  for (const w of windows) {
    const we = w.end;
    if (we <= from) continue;
    const segStart = Math.max(w.start, from);
    const available = we - segStart;
    if (available >= remaining) {
      return segStart + remaining;
    }
    remaining -= available;
  }
  return null;
}
function nextWorkingInstant(windows, from) {
  let best = null;
  for (const w of windows) {
    if (w.start <= from && w.end > from) return from;
    if (w.start > from && (best === null || w.start < best)) best = w.start;
  }
  return best ?? from;
}
function findSlot(args) {
  const { windows, durationHours, earliestStart, isFree } = args;
  if (windows.length === 0) {
    return null;
  }
  const durationMs = durationHours * HOUR_MS;
  let candidate = earliestStart;
  for (let guard = 0; guard < 1e5; guard++) {
    const windowIndex = windows.findIndex((w) => w.end > candidate);
    if (windowIndex === -1) {
      return null;
    }
    const startMs = Math.max(candidate, windows[windowIndex].start);
    let remaining = durationMs;
    let endMs = startMs;
    let i = windowIndex;
    while (remaining > 0) {
      if (i >= windows.length) {
        return null;
      }
      const wi = windows[i];
      const from = i === windowIndex ? startMs : wi.start;
      const available = wi.end - from;
      if (available >= remaining) {
        endMs = from + remaining;
        remaining = 0;
      } else {
        remaining -= Math.max(available, 0);
        i++;
      }
    }
    const check = isFree(startMs, endMs);
    if (check.free) {
      return { start: startMs, end: endMs };
    }
    let next = check.nextTryAfter ?? null;
    if (next === null || next <= candidate) {
      const nextBoundary = windows.map((w) => w.start).find((b) => b > startMs);
      next = nextBoundary ?? null;
      if (next === null) {
        return null;
      }
    }
    candidate = next;
  }
  return null;
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/people-utils.ts
function splitWindowByLocalDays(window, timeZone, source) {
  const segments = [];
  let cursor = window.start;
  let guard = 0;
  while (cursor < window.end && guard++ < 4e3) {
    const { dateKey, end: nextMidnight } = localDayOf(cursor, timeZone);
    const segmentEnd = nextMidnight < window.end ? nextMidnight : window.end;
    if (segmentEnd > cursor) {
      segments.push({ start: cursor, end: segmentEnd, dateKey, source });
    }
    cursor = segmentEnd;
  }
  return segments;
}
function splitWindowByRosterDays(window, timeZone, source) {
  if (window.end - window.start > DAY_MS) {
    return splitWindowByLocalDays(window, timeZone, source);
  }
  const { dateKey } = localDayOf(window.start, timeZone);
  return [{ start: window.start, end: window.end, dateKey, source }];
}
function mergeSegments(segments) {
  const result = [];
  let prevSource = -1;
  for (const segment of segments) {
    const prev = result[result.length - 1];
    if (prev && prevSource === segment.source && prev.end === segment.start) {
      prev.end = segment.end;
    } else {
      result.push({ start: segment.start, end: segment.end });
    }
    prevSource = segment.source;
  }
  return result;
}
function buildPeopleByWorkCenter(rows) {
  const map = /* @__PURE__ */ new Map();
  for (const row of rows) {
    let byDate = map.get(row.workCenterId);
    if (!byDate) {
      byDate = /* @__PURE__ */ new Map();
      map.set(row.workCenterId, byDate);
    }
    let employees = byDate.get(row.date);
    if (!employees) {
      employees = [];
      byDate.set(row.date, employees);
    }
    if (!employees.includes(row.employeeId)) {
      employees.push(row.employeeId);
    }
  }
  return map;
}
function buildAssignmentsByEmployee(peopleByWorkCenter) {
  const map = /* @__PURE__ */ new Map();
  for (const [workCenterId, byDate] of peopleByWorkCenter) {
    for (const [dateKey, employeeIds] of byDate) {
      for (const employeeId of employeeIds) {
        let byDateForEmployee = map.get(employeeId);
        if (!byDateForEmployee) {
          byDateForEmployee = /* @__PURE__ */ new Map();
          map.set(employeeId, byDateForEmployee);
        }
        let stations = byDateForEmployee.get(dateKey);
        if (!stations) {
          stations = /* @__PURE__ */ new Set();
          byDateForEmployee.set(dateKey, stations);
        }
        stations.add(workCenterId);
      }
    }
  }
  return map;
}
function buildAbsencesByEmployee(rows) {
  const map = /* @__PURE__ */ new Map();
  for (const row of rows) {
    let dates = map.get(row.employeeId);
    if (!dates) {
      dates = /* @__PURE__ */ new Set();
      map.set(row.employeeId, dates);
    }
    dates.add(row.date);
  }
  return map;
}
function subtractDates(windows, dates, timeZone) {
  if (dates.size === 0) return windows;
  const kept = [];
  for (const [index, window] of windows.entries()) {
    for (const segment of splitWindowByLocalDays(window, timeZone, index)) {
      if (!dates.has(segment.dateKey)) {
        kept.push(segment);
      }
    }
  }
  return mergeSegments(kept);
}
function withHolidays(absentByEmployee, employeeIds, holidayDates) {
  if (holidayDates.size === 0) return absentByEmployee;
  const result = /* @__PURE__ */ new Map();
  for (const [employeeId, dates] of absentByEmployee) {
    result.set(employeeId, new Set(dates));
  }
  for (const employeeId of employeeIds) {
    const dates = result.get(employeeId) ?? /* @__PURE__ */ new Set();
    for (const date of holidayDates) dates.add(date);
    result.set(employeeId, dates);
  }
  return result;
}
function subtractAbsences(windows, absentDates, timeZone) {
  if (absentDates.size === 0) return windows;
  return mergeSegments(
    windows.flatMap(
      (window, index) => splitWindowByRosterDays(window, timeZone, index)
    ).filter((segment) => !absentDates.has(segment.dateKey))
  );
}
function buildOvertimeByEmployee(rows) {
  const map = /* @__PURE__ */ new Map();
  for (const row of rows) {
    const overtime = row.overtimeHours ?? 0;
    if (overtime <= 0) continue;
    let byDate = map.get(row.employeeId);
    if (!byDate) {
      byDate = /* @__PURE__ */ new Map();
      map.set(row.employeeId, byDate);
    }
    byDate.set(row.date, Math.max(byDate.get(row.date) ?? 0, overtime));
  }
  return map;
}
function extendWindowsByOvertime(windows, overtimeByDate, timeZone) {
  if (overtimeByDate.size === 0) return windows;
  const lastWindowIndexByDate = /* @__PURE__ */ new Map();
  windows.forEach((window, index) => {
    const { dateKey } = splitWindowByRosterDays(window, timeZone, index).at(
      -1
    );
    const current = lastWindowIndexByDate.get(dateKey);
    if (current === void 0 || window.end > windows[current].end) {
      lastWindowIndexByDate.set(dateKey, index);
    }
  });
  const extended = windows.map((window) => ({ ...window }));
  for (const [dateKey, hours2] of overtimeByDate) {
    const index = lastWindowIndexByDate.get(dateKey);
    if (hours2 > 0 && index !== void 0) {
      const window = extended[index];
      const next = windows.filter((other) => other.start >= window.end).reduce((first, other) => Math.min(first, other.start), Infinity);
      window.end = Math.min(window.end + hours2 * HOUR_MS, next);
    }
  }
  return extended.sort((a, b) => a.start - b.start);
}
function buildPeopleBudgets(rows) {
  const map = /* @__PURE__ */ new Map();
  for (const row of rows) {
    let byDate = map.get(row.employeeId);
    if (!byDate) {
      byDate = /* @__PURE__ */ new Map();
      map.set(row.employeeId, byDate);
    }
    let dayRows = byDate.get(row.date);
    if (!dayRows) {
      dayRows = [];
      byDate.set(row.date, dayRows);
    }
    const hours2 = row.hours ?? null;
    const station = dayRows.find(
      (dayRow) => dayRow.workCenterId === row.workCenterId
    );
    if (station) {
      station.hours = station.hours === null || hours2 === null ? null : station.hours + hours2;
      continue;
    }
    dayRows.push({ workCenterId: row.workCenterId, hours: hours2 });
  }
  return map;
}
function clipWindowsToStation(windows, workCenterId, dates, dayRowsByDate, timeZone) {
  if (dates.size === 0) return [];
  const segmentsByDate = /* @__PURE__ */ new Map();
  for (const [index, window] of windows.entries()) {
    for (const segment of splitWindowByRosterDays(window, timeZone, index)) {
      if (!dates.has(segment.dateKey)) continue;
      const list = segmentsByDate.get(segment.dateKey) ?? [];
      list.push(segment);
      segmentsByDate.set(segment.dateKey, list);
    }
  }
  const kept = [];
  for (const [dateKey, segments] of segmentsByDate) {
    segments.sort((a, b) => a.start - b.start);
    const dayRows = dayRowsByDate?.get(dateKey);
    const isWholeDay = !dayRows || dayRows.length === 1 && dayRows[0].hours === null;
    if (isWholeDay) {
      kept.push(...segments);
      continue;
    }
    const timed = dayRows.filter((row) => row.hours !== null);
    const wholeShift = dayRows.filter((row) => row.hours === null);
    const own = dayRows.find((row) => row.workCenterId === workCenterId);
    if (!own) {
      kept.push(...segments);
      continue;
    }
    const timedMs = (rows) => rows.reduce((sum, row) => sum + (row.hours ?? 0) * HOUR_MS, 0);
    let offsetMs;
    let budgetMs;
    if (own.hours !== null) {
      offsetMs = timedMs(timed.slice(0, timed.indexOf(own)));
      budgetMs = own.hours * HOUR_MS;
    } else {
      const dayMs = segments.reduce((sum, s) => sum + (s.end - s.start), 0);
      const shareMs = Math.max(0, dayMs - timedMs(timed)) / wholeShift.length;
      const index = wholeShift.indexOf(own);
      offsetMs = timedMs(timed) + index * shareMs;
      budgetMs = index === wholeShift.length - 1 ? Number.POSITIVE_INFINITY : shareMs;
    }
    let toSkip = offsetMs;
    let toKeep = budgetMs;
    for (const segment of segments) {
      const lengthMs = segment.end - segment.start;
      if (toSkip >= lengthMs) {
        toSkip -= lengthMs;
        continue;
      }
      if (toKeep <= 0) break;
      const startMs = segment.start + toSkip;
      toSkip = 0;
      const takeMs = Math.min(segment.end - startMs, toKeep);
      if (takeMs > 0) {
        kept.push({
          start: startMs,
          end: startMs + takeMs,
          dateKey,
          source: segment.source
        });
        toKeep -= takeMs;
      }
    }
  }
  kept.sort((a, b) => a.start - b.start);
  return mergeSegments(kept);
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/machine-availability.ts
function expandLadderShifts(rows, rangeStart, rangeEnd) {
  const byTz = /* @__PURE__ */ new Map();
  for (const r of rows) {
    const list = byTz.get(r.timezone) ?? [];
    list.push({
      dayOfWeek: r.dayOfWeek,
      startTime: r.startTime,
      endTime: r.endTime
    });
    byTz.set(r.timezone, list);
  }
  const lists = Array.from(byTz.entries()).map(
    ([tz, shifts]) => expandCalendar(shifts, rangeStart, rangeEnd, tz)
  );
  return unionWindows(lists);
}
function resolveOne(wc, wcShifts, locationShifts, rangeStart, rangeEnd) {
  if (wc.alwaysOn) {
    return [
      {
        start: rangeStart,
        end: rangeEnd
      }
    ];
  }
  if (wcShifts.length > 0) {
    return expandLadderShifts(wcShifts, rangeStart, rangeEnd);
  }
  if (locationShifts.length > 0) {
    return expandLadderShifts(locationShifts, rangeStart, rangeEnd);
  }
  return expandCalendar(
    STOCK_WEEK_SHIFTS,
    rangeStart,
    rangeEnd,
    wc.timezone || "UTC"
  );
}
function resolveWorkCenterWindows(args) {
  const {
    workCenters,
    workCenterShiftRows,
    locationShiftRows,
    rangeStart,
    rangeEnd
  } = args;
  const wcShiftsByWc = /* @__PURE__ */ new Map();
  for (const r of workCenterShiftRows) {
    const list = wcShiftsByWc.get(r.workCenterId) ?? [];
    list.push(r);
    wcShiftsByWc.set(r.workCenterId, list);
  }
  const locShiftsByLoc = /* @__PURE__ */ new Map();
  for (const r of locationShiftRows) {
    const list = locShiftsByLoc.get(r.locationId) ?? [];
    list.push(r);
    locShiftsByLoc.set(r.locationId, list);
  }
  const result = /* @__PURE__ */ new Map();
  for (const wc of workCenters) {
    const locShifts = wc.locationId != null ? locShiftsByLoc.get(wc.locationId) ?? [] : [];
    result.set(
      wc.id,
      resolveOne(
        wc,
        wcShiftsByWc.get(wc.id) ?? [],
        locShifts,
        rangeStart,
        rangeEnd
      )
    );
  }
  return result;
}
function resolveLocationWindows(args) {
  const { timezone, locationShiftRows, rangeStart, rangeEnd } = args;
  if (locationShiftRows.length > 0) {
    return expandLadderShifts(locationShiftRows, rangeStart, rangeEnd);
  }
  return expandCalendar(
    STOCK_WEEK_SHIFTS,
    rangeStart,
    rangeEnd,
    timezone || "UTC"
  );
}
function closeHolidays(args) {
  const { windowsByWorkCenter, workCenters, holidayDates } = args;
  if (holidayDates.size === 0) return windowsByWorkCenter;
  const result = new Map(windowsByWorkCenter);
  for (const wc of workCenters) {
    const windows = result.get(wc.id);
    if (!windows || wc.alwaysOn) continue;
    result.set(wc.id, subtractDates(windows, holidayDates, wc.timezone));
  }
  return result;
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/need-by-calculator.ts
var MAX_CONSECUTIVE_CLOSED_DAYS = 366;
var MIN_HOURS_PER_DAY = 1;
function subtractWorkingDays(isoDate, days, isWorkingDay) {
  let date = $fae977aafc393c5c$export$6b862160d295c8e(isoDate);
  let remaining = days;
  let consecutiveClosed = 0;
  while (remaining > 0) {
    date = date.subtract({ days: 1 });
    if (consecutiveClosed >= MAX_CONSECUTIVE_CLOSED_DAYS || isWorkingDay(date.toString())) {
      remaining--;
      if (consecutiveClosed < MAX_CONSECUTIVE_CLOSED_DAYS) {
        consecutiveClosed = 0;
      }
    } else {
      consecutiveClosed++;
    }
  }
  return date.toString();
}
function computeNeedByDates(args) {
  const { operations, graph, jobDueDate, calendarHoursPerDay, workingDayTest } = args;
  const result = /* @__PURE__ */ new Map();
  if (!jobDueDate) {
    for (const op of operations) {
      result.set(op.id, null);
    }
    return result;
  }
  const anchor = jobDueDate.slice(0, 10);
  const operationMap = /* @__PURE__ */ new Map();
  for (const op of operations) {
    operationMap.set(op.id, op);
  }
  const targets = /* @__PURE__ */ new Map();
  const visiting = /* @__PURE__ */ new Set();
  const isWorkingDayFor = (workCenterId) => (isoDate) => workingDayTest(workCenterId ?? null, isoDate);
  const durationDaysFor = (op) => {
    const hoursPerDay = calendarHoursPerDay(op.workCenterId ?? null);
    if (!Number.isFinite(hoursPerDay) || hoursPerDay <= 0) {
      return 1;
    }
    return Math.max(Math.ceil(op.durationHours / hoursPerDay), 1);
  };
  const partnerOf = (op) => {
    const siblings = operations.filter(
      (candidate) => (candidate.jobMakeMethodId ?? null) === (op.jobMakeMethodId ?? null)
    ).sort((a, b) => (a.order ?? 0) - (b.order ?? 0));
    const index = siblings.findIndex((candidate) => candidate.id === op.id);
    for (let i = index - 1; i >= 0; i--) {
      if (siblings[i].operationOrder !== "With Previous") {
        return siblings[i];
      }
    }
    return null;
  };
  const resolveTarget = (opId) => {
    const known = targets.get(opId);
    if (known) return known;
    const op = operationMap.get(opId);
    if (!op) return null;
    if (visiting.has(opId)) return null;
    visiting.add(opId);
    try {
      const target = computeTarget(op);
      targets.set(opId, target);
      return target;
    } finally {
      visiting.delete(opId);
    }
  };
  const computeTarget = (op) => {
    if (op.manuallyScheduled && op.dueDate) {
      const dueDate2 = op.dueDate.slice(0, 10);
      return {
        dueDate: dueDate2,
        startDate: subtractWorkingDays(
          dueDate2,
          durationDaysFor(op),
          isWorkingDayFor(op.workCenterId)
        )
      };
    }
    if (op.operationOrder === "With Previous") {
      const partner = partnerOf(op);
      if (partner) {
        const copied = resolveTarget(partner.id);
        if (copied) {
          return { ...copied };
        }
      }
    }
    const dependents = graph.getDependents(op.id);
    let dueDate = anchor;
    if (dependents.length > 0) {
      const constraints = [];
      for (const dependentId of dependents) {
        const dependentOp = operationMap.get(dependentId);
        const dependentTarget = resolveTarget(dependentId);
        if (!dependentTarget) continue;
        let constraint = dependentTarget.startDate;
        const operationLeadTime = dependentOp?.operationLeadTime ?? 0;
        if (operationLeadTime > 0) {
          constraint = subtractWorkingDays(
            constraint,
            operationLeadTime,
            isWorkingDayFor(dependentOp?.workCenterId)
          );
        }
        constraints.push(constraint);
      }
      if (constraints.length > 0) {
        dueDate = constraints.reduce((a, b) => a < b ? a : b);
      }
    }
    return {
      dueDate,
      startDate: subtractWorkingDays(
        dueDate,
        durationDaysFor(op),
        isWorkingDayFor(op.workCenterId)
      )
    };
  };
  for (const opId of graph.topologicalSort("reverse")) {
    resolveTarget(opId);
  }
  for (const op of operations) {
    result.set(op.id, resolveTarget(op.id)?.dueDate ?? null);
  }
  return result;
}
function calendarAdapters({
  workCenterCalendars,
  locationDefaultWindows
}, timezone) {
  const utcWeekday = (isoDate) => $14e0f24ef4ac5c92$export$2061056d06d7cdf7($fae977aafc393c5c$export$6b862160d295c8e(isoDate), "en-US");
  const buildProfile = (windows) => {
    const minutesByDate = /* @__PURE__ */ new Map();
    for (const window of windows) {
      let cursor = window.start;
      while (cursor < window.end) {
        const day2 = localDayOf(cursor, timezone);
        const sliceEnd = Math.min(window.end, day2.end);
        minutesByDate.set(
          day2.dateKey,
          (minutesByDate.get(day2.dateKey) ?? 0) + (sliceEnd - cursor) / MINUTE_MS
        );
        cursor = sliceEnd;
      }
    }
    const minutesByWeekday = Array.from({ length: 7 }, () => []);
    for (const [date, minutes] of minutesByDate) {
      minutesByWeekday[utcWeekday(date)].push(minutes);
    }
    const openWeekdays = minutesByWeekday.map((minutes) => minutes.length > 0);
    const weekdayMedians = minutesByWeekday.flatMap((minutes) => {
      minutes.sort((a, b) => a - b);
      return minutes[Math.floor(minutes.length / 2)] ?? [];
    });
    const hoursPerDay = weekdayMedians.length > 0 ? Math.max(
      weekdayMedians.reduce((a, b) => a + b, 0) / weekdayMedians.length / 60,
      MIN_HOURS_PER_DAY
    ) : MIN_HOURS_PER_DAY;
    return { hoursPerDay, openWeekdays };
  };
  const profiles = /* @__PURE__ */ new Map();
  const profileFor = (workCenterId) => {
    const key = workCenterId ?? "";
    let profile = profiles.get(key);
    if (!profile) {
      const windows = workCenterId === null ? locationDefaultWindows : workCenterCalendars.get(workCenterId) ?? locationDefaultWindows;
      profile = buildProfile(windows);
      profiles.set(key, profile);
    }
    return profile;
  };
  return {
    calendarHoursPerDay: (workCenterId) => profileFor(workCenterId).hoursPerDay,
    // Weekly-pattern test, NOT literal window presence — see CalendarProfile.
    workingDayTest: (workCenterId, isoDate) => profileFor(workCenterId).openWeekdays[utcWeekday(isoDate.slice(0, 10))] === true
  };
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/conflict-messages.ts
function classifyLatePlacement(args) {
  const { waitedMs, wait, dominantDep, staffed, startsWhenDependencyEnds } = args;
  if (dominantDep && startsWhenDependencyEnds) {
    return {
      kind: "inherited-delay",
      predecessorDescription: dominantDep.description
    };
  }
  if (waitedMs > 0) {
    if (wait?.resource === "machine") {
      if (wait.blockers)
        return { kind: "machine-queue", blockers: wait.blockers };
      if (wait.ownJobAhead) return { kind: "machine-own-job" };
      return { kind: "machine-wait" };
    }
    if (staffed) return { kind: "people-wait" };
    if (wait?.blockers)
      return { kind: "operator-queue", blockers: wait.blockers };
    if (wait?.ownJobAhead) return { kind: "own-job-queue" };
    return { kind: "operator-wait" };
  }
  if (dominantDep) {
    return {
      kind: "inherited-delay",
      predecessorDescription: dominantDep.description
    };
  }
  return { kind: "no-runway" };
}
function formatWaitDuration(ms) {
  const totalMinutes = Math.round(ms / 6e4);
  if (totalMinutes < 60) return `${totalMinutes}m`;
  const totalHours = Math.floor(totalMinutes / 60);
  if (totalHours < 24) {
    const minutes = totalMinutes % 60;
    return minutes > 0 ? `${totalHours}h ${minutes}m` : `${totalHours}h`;
  }
  const days = Math.floor(totalHours / 24);
  const hours2 = totalHours % 24;
  return hours2 > 0 ? `${days}d ${hours2}h` : `${days}d`;
}
function composePlacementNote(cause, waitedMs) {
  switch (cause.kind) {
    case "machine-queue":
      return `Waited ${formatWaitDuration(waitedMs)} for the work center \u2014 ${cause.blockers}`;
    case "machine-own-job":
      return `Waited ${formatWaitDuration(
        waitedMs
      )} for the work center \u2014 busy with earlier operations in this job`;
    case "machine-wait":
      return `Waited ${formatWaitDuration(
        waitedMs
      )} for the work center to be available`;
    case "operator-queue":
      return `Waited ${formatWaitDuration(waitedMs)} for a qualified operator \u2014 ${cause.blockers}`;
    case "own-job-queue":
      return `Waited ${formatWaitDuration(
        waitedMs
      )} for a qualified operator \u2014 busy with earlier operations in this job`;
    case "operator-wait":
      return `Waited ${formatWaitDuration(
        waitedMs
      )} for a qualified operator to be available`;
    case "people-wait":
      return `Waited ${formatWaitDuration(waitedMs)} for the assigned people`;
    case "inherited-delay":
      return cause.predecessorDescription ? `Starts after "${cause.predecessorDescription}" finishes` : "Starts after an earlier operation in this job finishes";
    case "no-runway":
    case "outside-processing":
    case "batch":
      return null;
  }
}
function composeNoFreeOperator(abilityName, qualifiedCount, assignedHere = false) {
  if (assignedHere) {
    return `No free operator for ${abilityName}: the qualified people assigned here can't cover it on their assigned days`;
  }
  const people = qualifiedCount === 1 ? "the 1 person qualified is" : `all ${qualifiedCount} people qualified are`;
  return `No free operator for ${abilityName}: ${people} assigned to other stations on the manning board`;
}
function composeLateConflict(finishDate, jobDueDate, cause) {
  const late = `Finishes ${finishDate} but the job is due ${jobDueDate}`;
  switch (cause.kind) {
    case "machine-queue":
      return `${late} \u2014 waited for the work center, ${cause.blockers}`;
    case "machine-own-job":
      return `${late} \u2014 waited for the work center, busy with earlier operations in this job`;
    case "machine-wait":
      return `${late} \u2014 waited for the work center to be available`;
    case "operator-queue":
      return `${late} \u2014 waited for a qualified operator, ${cause.blockers}`;
    case "own-job-queue":
      return `${late} \u2014 waited for a qualified operator, busy with earlier operations in this job`;
    case "operator-wait":
      return `${late} \u2014 waited for a qualified operator to be available`;
    case "people-wait":
      return `${late} \u2014 waited for the assigned people to be available`;
    case "inherited-delay":
      return `${late} \u2014 starts late because it waits for ${cause.predecessorDescription ? `"${cause.predecessorDescription}"` : "an earlier operation"} earlier in this job; its own work center was free`;
    case "no-runway":
      return `${late} \u2014 not enough time remains before the due date`;
    case "outside-processing":
      return `${late} \u2014 outside processing pushes it past the due date`;
    case "batch":
      return `${late} \u2014 it runs in ${cause.batchReadableId ? `batch ${cause.batchReadableId}` : "a batch"}, scheduled with the other jobs in it`;
  }
}
function composeBatchPredecessorConflict(args) {
  const batch = args.batchReadableId ? `Batch ${args.batchReadableId}` : "The operation's batch";
  const predecessor = args.predecessorDescription ? `"${args.predecessorDescription}"` : "an earlier operation";
  return `${batch} is scheduled to start before ${predecessor} in this job is projected to finish \u2014 the next replan re-anchors the batch`;
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/operator-eligibility.ts
function isEligibleOperator(employee, earliestStart, timeZone = "UTC") {
  const startDateStr = businessDayFromMs(earliestStart, timeZone);
  return employee.expiresAt === null || employee.expiresAt > startDateStr;
}
function clipToQualification(windows, expiresAt, timeZone = "UTC") {
  if (expiresAt === null) return windows;
  const qualifiedUntil = $fae977aafc393c5c$export$6b862160d295c8e(expiresAt.slice(0, 10)).toDate(timeZone).getTime();
  return windows.flatMap(
    (w) => w.start >= qualifiedUntil ? [] : [{ ...w, end: Math.min(w.end, qualifiedUntil) }]
  );
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/slot-allocator.ts
function isConflict(r) {
  return "conflict" in r;
}
function formatBlockingJobs(reservations, from, to) {
  if (to <= from) return null;
  const opCountByJob = /* @__PURE__ */ new Map();
  for (const r of reservations) {
    if (!r.readableJobId) continue;
    if (r.startAt < to && r.endAt > from) {
      opCountByJob.set(
        r.readableJobId,
        (opCountByJob.get(r.readableJobId) ?? 0) + 1
      );
    }
  }
  if (opCountByJob.size === 0) return null;
  const ranked = Array.from(opCountByJob.entries()).sort(
    (a, b) => b[1] - a[1] || a[0].localeCompare(b[0])
  );
  const MAX_JOBS = 3;
  const parts = ranked.slice(0, MAX_JOBS).map(
    ([jobId, count]) => `${jobId} (${count} ${count === 1 ? "op" : "ops"})`
  );
  const overflow = ranked.length - MAX_JOBS;
  if (overflow > 0) {
    parts.push(`+${overflow} more`);
  }
  return `queued behind ${parts.join(", ")}`;
}
function machineCalendar(reservations) {
  const byEnd = [...reservations].sort((a, b) => a.endAt - b.endAt);
  return (start, end) => {
    for (let i = firstAfter(byEnd, start, (r) => r.endAt); i < byEnd.length; i++) {
      const r = byEnd[i];
      if (r.startAt < end) return { free: false, nextTryAfter: r.endAt };
    }
    return { free: true };
  };
}
function firstAfter(items, at, keyOf) {
  let lo = 0;
  let hi = items.length;
  while (lo < hi) {
    const mid = lo + hi >> 1;
    if (keyOf(items[mid]) > at) hi = mid;
    else lo = mid + 1;
  }
  return lo;
}
function rosterOf(members, busyByEmployee) {
  return members.map((member) => {
    const busy = busyByEmployee.get(member.employeeId) ?? [];
    return {
      ...member,
      bookings: unionWindows([
        busy.map((r) => ({ start: r.startAt, end: r.endAt }))
      ]),
      bookedMs: busy.reduce((sum, r) => sum + (r.endAt - r.startAt), 0)
    };
  });
}
function availabilityAt(member, t) {
  const endOf = (w) => w.end;
  const shift2 = member.windows[firstAfter(member.windows, t, endOf)];
  if (!shift2) return { free: false, until: Number.POSITIVE_INFINITY };
  if (shift2.start > t) return { free: false, until: shift2.start };
  const booking = member.bookings[firstAfter(member.bookings, t, endOf)];
  if (!booking) return { free: true, until: shift2.end };
  return booking.start > t ? { free: true, until: Math.min(shift2.end, booking.start) } : { free: false, until: booking.end };
}
function* staffedStretches(roster, from, horizonEnd) {
  let start = from;
  while (start < horizonEnd) {
    let end = horizonEnd;
    const available = [];
    for (const member of roster) {
      const { free, until } = availabilityAt(member, start);
      if (free) available.push(member);
      if (until < end) end = until;
    }
    if (available.length > 0) yield { start, end, available };
    start = end;
  }
}
function simulateAttended(args) {
  const { from, attendedHours, roster, horizonEnd } = args;
  if (attendedHours <= 0) {
    return { segments: [], start: from, attendedEnd: from };
  }
  const attendedMs = Math.round(attendedHours * HOUR_MS);
  let accumulatedMs = 0;
  const segments = [];
  let incumbent = null;
  for (const stretch of staffedStretches(roster, from, horizonEnd)) {
    const person = stretch.available.find((m) => m.employeeId === incumbent) ?? stretch.available.reduce(
      (best, m) => m.bookedMs < best.bookedMs || m.bookedMs === best.bookedMs && m.employeeId < best.employeeId ? m : best
    );
    const takeMs = Math.min(
      stretch.end - stretch.start,
      attendedMs - accumulatedMs
    );
    const segEnd = stretch.start + takeMs;
    const last = segments[segments.length - 1];
    if (last && last.employeeId === person.employeeId && last.endAt === stretch.start) {
      last.endAt = segEnd;
    } else {
      segments.push({
        employeeId: person.employeeId,
        startAt: stretch.start,
        endAt: segEnd
      });
    }
    accumulatedMs += takeMs;
    incumbent = person.employeeId;
    if (accumulatedMs >= attendedMs) {
      return { segments, start: segments[0].startAt, attendedEnd: segEnd };
    }
  }
  return null;
}
function simulateAttendedTeam(args) {
  const { from, setupHours, laborHours, roster, horizonEnd } = args;
  const setupMs = Math.round(setupHours * HOUR_MS);
  const laborMs = Math.round(laborHours * HOUR_MS);
  if (setupMs + laborMs <= 0) {
    return {
      segments: [],
      start: from,
      attendedEnd: from,
      laborActiveWallMs: 0
    };
  }
  let setupDoneMs = 0;
  let laborDoneMs = 0;
  let laborActiveWallMs = 0;
  const segments = [];
  const lastSegmentByEmployee = /* @__PURE__ */ new Map();
  const bookAll = (available, startMs, endMs) => {
    for (const m of available) {
      const last = lastSegmentByEmployee.get(m.employeeId);
      if (last && last.endAt === startMs) {
        last.endAt = endMs;
      } else {
        const segment = {
          employeeId: m.employeeId,
          startAt: startMs,
          endAt: endMs
        };
        segments.push(segment);
        lastSegmentByEmployee.set(m.employeeId, segment);
      }
    }
  };
  for (const { start, end, available } of staffedStretches(
    roster,
    from,
    horizonEnd
  )) {
    let cursor = start;
    while (cursor < end) {
      if (setupDoneMs < setupMs) {
        const take = Math.min(end - cursor, setupMs - setupDoneMs);
        bookAll(available, cursor, cursor + take);
        setupDoneMs += take;
        cursor += take;
      } else if (laborDoneMs < laborMs) {
        const n = available.length;
        const wallNeeded = Math.ceil((laborMs - laborDoneMs) / n);
        const take = Math.min(end - cursor, wallNeeded);
        bookAll(available, cursor, cursor + take);
        laborDoneMs = Math.min(laborMs, laborDoneMs + take * n);
        laborActiveWallMs += take;
        cursor += take;
      }
      if (setupDoneMs >= setupMs && laborDoneMs >= laborMs) {
        return {
          segments,
          start: segments[0].startAt,
          attendedEnd: cursor,
          laborActiveWallMs
        };
      }
    }
  }
  return null;
}
function allocateAttendedOperation(args) {
  const {
    attendedHours,
    totalHours,
    earliestStart,
    horizonEnd,
    capacity,
    members,
    busyByEmployee,
    team
  } = args;
  const timeZone = args.timeZone ?? "UTC";
  const handsOnHours = team ? team.setupHours + team.laborHours : attendedHours;
  if (handsOnHours <= 0 && totalHours <= 0) {
    return {
      start: earliestStart,
      attendedEnd: earliestStart,
      end: earliestStart,
      segments: [],
      wait: null
    };
  }
  if (handsOnHours > 0 && members.length === 0) {
    return { conflict: "No qualified operator available" };
  }
  const remainderMs = Math.round(
    Math.max(0, totalHours - attendedHours) * HOUR_MS
  );
  const exhausted = {
    conflict: handsOnHours > 0 ? `No slot with both an open work center and a qualified operator available before ${businessDayFromMs(
      horizonEnd,
      timeZone
    )}` : `No work center capacity available before ${businessDayFromMs(
      horizonEnd,
      timeZone
    )}`
  };
  const roster = rosterOf(members, busyByEmployee);
  const machineFree = machineCalendar(capacity.reservations);
  const isMachineOnly = handsOnHours <= 0;
  let cursor = earliestStart;
  let machineHopped = false;
  for (let guard = 0; guard < 1e5; guard++) {
    if (isMachineOnly) cursor = nextWorkingInstant(capacity.windows, cursor);
    if (cursor >= horizonEnd) {
      return exhausted;
    }
    let sim;
    let laborActiveWallMs = 0;
    if (team) {
      const teamSim = simulateAttendedTeam({
        from: cursor,
        setupHours: team.setupHours,
        laborHours: team.laborHours,
        roster,
        horizonEnd
      });
      sim = teamSim;
      laborActiveWallMs = teamSim?.laborActiveWallMs ?? 0;
    } else {
      sim = simulateAttended({
        from: cursor,
        attendedHours,
        roster,
        horizonEnd
      });
    }
    if (!sim) {
      return {
        conflict: `No qualified operator availability before ${businessDayFromMs(
          horizonEnd,
          timeZone
        )}`
      };
    }
    const unattendedMs = team ? Math.max(0, Math.round(team.machineHours * HOUR_MS) - laborActiveWallMs) : remainderMs;
    const end = addWorkingTime(sim.attendedEnd, unattendedMs, capacity.windows);
    if (end === null || end > horizonEnd) {
      return exhausted;
    }
    const machine = machineFree(sim.start, end);
    if (!machine.free) {
      machineHopped = true;
      const next = machine.nextTryAfter;
      cursor = next !== void 0 && next > cursor ? next : cursor + 6e4;
      continue;
    }
    const waitedMs = sim.start - earliestStart;
    let wait = null;
    if (waitedMs > 0) {
      const resource = !isMachineOnly && (sim.start > cursor || !machineHopped) ? "operator" : "machine";
      const source = resource === "machine" ? capacity.reservations : members.flatMap((m) => busyByEmployee.get(m.employeeId) ?? []);
      wait = {
        resource,
        blockers: formatBlockingJobs(source, earliestStart, sim.start),
        ownJobAhead: source.some(
          (r) => !r.readableJobId && r.startAt < sim.start && r.endAt > earliestStart
        )
      };
    }
    return {
      start: sim.start,
      attendedEnd: sim.attendedEnd,
      end,
      segments: sim.segments,
      wait
    };
  }
  return exhausted;
}
function allocateOperation(args) {
  const { durationHours, earliestStart, horizonEnd, capacity } = args;
  const timeZone = args.timeZone ?? "UTC";
  if (durationHours <= 0) {
    return { start: earliestStart, end: earliestStart, wait: null };
  }
  const windows = capacity.windows.filter((w) => w.start < horizonEnd);
  if (windows.length === 0) {
    return {
      conflict: `No working time available at work center before ${businessDayFromMs(
        horizonEnd,
        timeZone
      )}`
    };
  }
  const machineFree = machineCalendar(capacity.reservations);
  const slot = findSlot({
    windows,
    durationHours,
    earliestStart,
    isFree: (start, end) => {
      if (end > horizonEnd) {
        return { free: false };
      }
      return machineFree(start, end);
    }
  });
  if (!slot) {
    return {
      conflict: `No work center capacity available before ${businessDayFromMs(
        horizonEnd,
        timeZone
      )}`
    };
  }
  const waitedMs = slot.start - earliestStart;
  let wait = null;
  if (waitedMs > 0) {
    wait = {
      resource: "machine",
      blockers: formatBlockingJobs(
        capacity.reservations,
        earliestStart,
        slot.start
      ),
      ownJobAhead: capacity.reservations.some(
        (r) => !r.readableJobId && r.startAt < slot.start && r.endAt > earliestStart
      )
    };
  }
  return { start: slot.start, end: slot.end, wait };
}

// ../../carbon-org/carbon/packages/planning/src/scheduling/work-center-selector.ts
function peopleInfoForWorkCenter(ctx, workCenterId) {
  const byDate = ctx.peopleByWorkCenter.get(workCenterId);
  if (!byDate || byDate.size === 0) return null;
  const memberPeopleDates = /* @__PURE__ */ new Map();
  for (const [dateKey, employeeIds] of byDate) {
    for (const employeeId of employeeIds) {
      let dates = memberPeopleDates.get(employeeId);
      if (!dates) {
        dates = /* @__PURE__ */ new Set();
        memberPeopleDates.set(employeeId, dates);
      }
      dates.add(dateKey);
    }
  }
  return { memberPeopleDates };
}
function topologicalPlacementOrder(operations, dependencies, runsNow = () => false) {
  const opById = new Map(operations.map((o) => [o.id, o]));
  const inDegree = /* @__PURE__ */ new Map();
  for (const o of operations) inDegree.set(o.id, 0);
  const dependents = /* @__PURE__ */ new Map();
  const seenEdge = /* @__PURE__ */ new Set();
  for (const d of dependencies) {
    if (!opById.has(d.operationId) || !opById.has(d.dependsOnId)) continue;
    if (runsNow(opById.get(d.operationId))) continue;
    const key = `${d.operationId}<-${d.dependsOnId}`;
    if (seenEdge.has(key)) continue;
    seenEdge.add(key);
    inDegree.set(d.operationId, (inDegree.get(d.operationId) ?? 0) + 1);
    const list = dependents.get(d.dependsOnId) ?? [];
    list.push(d.operationId);
    dependents.set(d.dependsOnId, list);
  }
  const cmp = (a, b) => {
    const ar = runsNow(a);
    if (ar !== runsNow(b)) return ar ? -1 : 1;
    const ao = a.order ?? 0;
    const bo = b.order ?? 0;
    if (ao !== bo) return ao - bo;
    return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
  };
  const ready = operations.filter((o) => (inDegree.get(o.id) ?? 0) === 0).sort(cmp);
  const result = [];
  while (ready.length > 0) {
    const op = ready.shift();
    result.push(op);
    for (const depId of dependents.get(op.id) ?? []) {
      const deg = (inDegree.get(depId) ?? 0) - 1;
      inDegree.set(depId, deg);
      if (deg === 0) {
        const depOp = opById.get(depId);
        if (!depOp) continue;
        let lo = 0;
        let hi = ready.length;
        while (lo < hi) {
          const mid = lo + hi >> 1;
          if (cmp(ready[mid], depOp) <= 0) lo = mid + 1;
          else hi = mid;
        }
        ready.splice(lo, 0, depOp);
      }
    }
  }
  if (result.length < operations.length) {
    const done = new Set(result.map((o) => o.id));
    for (const o of [...operations].sort(cmp)) {
      if (!done.has(o.id)) result.push(o);
    }
  }
  return result;
}
function workCenterPools(processes, workCenters) {
  const workCentersByProcess = /* @__PURE__ */ new Map();
  const processNames = /* @__PURE__ */ new Map();
  const activeWorkCenters = /* @__PURE__ */ new Set();
  for (const wc of workCenters) {
    if (wc.id) {
      activeWorkCenters.add(wc.id);
    }
  }
  for (const process of processes) {
    if (process.id && process.name) {
      processNames.set(process.id, process.name);
    }
    if (process.workCenters && process.id) {
      const validWorkCenters = process.workCenters.filter(
        (wcId) => activeWorkCenters.has(wcId)
      );
      workCentersByProcess.set(process.id, validWorkCenters);
    }
  }
  return { workCentersByProcess, processNames, activeWorkCenters };
}
var WorkCenterSelector = class {
  workCentersByProcess;
  processNames;
  activeWorkCenters;
  finiteContext = null;
  plannedReservations = [];
  constructor(pools) {
    this.workCentersByProcess = pools.workCentersByProcess;
    this.processNames = pools.processNames;
    this.activeWorkCenters = pools.activeWorkCenters;
  }
  setFiniteContext(context) {
    this.finiteContext = context;
  }
  getPlannedReservations() {
    return this.plannedReservations;
  }
  /** Candidate work centers across a set of processes (for capacity preload). */
  getAllCandidateWorkCenterIds(processIds) {
    const ids = /* @__PURE__ */ new Set();
    for (const processId of processIds) {
      if (!processId) continue;
      for (const wcId of this.getWorkCentersForProcess(processId)) {
        ids.add(wcId);
      }
    }
    return Array.from(ids);
  }
  /**
   * Get work centers that support a given process
   */
  getWorkCentersForProcess(processId) {
    return this.workCentersByProcess.get(processId) ?? [];
  }
  /**
   * Check if a work center is valid (exists and is active at this location)
   */
  isValidWorkCenter(workCenterId) {
    return this.activeWorkCenters.has(workCenterId);
  }
  /**
   * Select work centers for multiple operations: for each operation, walk
   * forward to the first span where the work center is free (capacity 1)
   * AND (when the process requires an ability) the attended window can be
   * staffed by qualified, un-booked people (relay across shifts; pause when
   * nobody is free). Pick the candidate work center with the earliest
   * finish — a busy machine yields a later finish, so this load-balances
   * across candidates naturally (tie → least reserved time, preferring the
   * emptier machine). Conflicts surface on the selection, never fail hard.
   */
  selectWorkCentersForOperations(operations, options) {
    const jobDueDate = options?.jobDueDate ?? null;
    const batchPlacements = options?.batchPlacements ?? null;
    const ctx = this.finiteContext;
    if (!ctx) {
      throw new Error(
        "WorkCenterSelector: finite context not set \u2014 call setFiniteContext() first"
      );
    }
    const selections = /* @__PURE__ */ new Map();
    this.plannedReservations = [];
    const depsByOperation = /* @__PURE__ */ new Map();
    for (const d of ctx.dependencies) {
      const list = depsByOperation.get(d.operationId) ?? [];
      list.push(d.dependsOnId);
      depsByOperation.set(d.operationId, list);
    }
    const placedEndByOperation = /* @__PURE__ */ new Map();
    const descriptionById = /* @__PURE__ */ new Map();
    for (const o of operations) {
      if (o.description) descriptionById.set(o.id, o.description);
    }
    const runsNow = (op) => isOperationStarted(op) && op.operationType !== "Outside Processing" && !batchPlacements?.has(op.id);
    const sorted = topologicalPlacementOrder(
      operations,
      ctx.dependencies,
      runsNow
    );
    for (const op of sorted) {
      const batchPlacement = batchPlacements?.get(op.id);
      if (batchPlacement) {
        let conflict = batchPlacement.conflict;
        if (!conflict) {
          for (const depId of depsByOperation.get(op.id) ?? []) {
            const depEnd = placedEndByOperation.get(depId);
            if (depEnd !== void 0 && depEnd > batchPlacement.startAt) {
              conflict = composeBatchPredecessorConflict({
                batchReadableId: batchPlacement.batchReadableId,
                predecessorDescription: descriptionById.get(depId) ?? null
              });
              break;
            }
          }
        }
        if (!conflict && jobDueDate) {
          const placedEndDate = businessDayFromMs(
            batchPlacement.endAt,
            ctx.timeZone
          );
          if (placedEndDate > jobDueDate) {
            conflict = composeLateConflict(placedEndDate, jobDueDate, {
              kind: "batch",
              batchReadableId: batchPlacement.batchReadableId
            });
          }
        }
        placedEndByOperation.set(op.id, batchPlacement.endAt);
        selections.set(op.id, {
          workCenterId: batchPlacement.workCenterId,
          priority: 0,
          placedStart: msToInstantIso(batchPlacement.startAt),
          placedEnd: msToInstantIso(batchPlacement.endAt),
          conflict
        });
        continue;
      }
      if (op.operationType === "Outside Processing") {
        if (op.manuallyScheduled) {
          if (op.dueDate) {
            const end2 = shiftTimeToDate(
              $fae977aafc393c5c$export$6b862160d295c8e(op.dueDate).add({ days: 1 }),
              "00:00",
              ctx.timeZone
            ) - 1;
            const start2 = Math.min(
              shiftTimeToDate(
                $fae977aafc393c5c$export$6b862160d295c8e(op.startDate ?? op.dueDate),
                "00:00",
                ctx.timeZone
              ),
              end2
            );
            placedEndByOperation.set(op.id, end2);
            selections.set(op.id, {
              // It runs at the supplier: a stored work center is a stale
              // in-house one and must not join that machine's queue.
              workCenterId: null,
              priority: 0,
              placedStart: msToInstantIso(start2),
              placedEnd: msToInstantIso(end2),
              conflict: jobDueDate && op.dueDate > jobDueDate ? composeLateConflict(op.dueDate, jobDueDate, {
                kind: "outside-processing"
              }) : null
            });
          }
          continue;
        }
        let earliestMs2 = ctx.now;
        if (op.startDate) {
          earliestMs2 = Math.max(earliestMs2, toInstantMs(op.startDate));
        }
        for (const depId of depsByOperation.get(op.id) ?? []) {
          const depEnd = placedEndByOperation.get(depId);
          if (depEnd !== void 0) {
            earliestMs2 = Math.max(earliestMs2, depEnd);
          }
        }
        if (op.materialReadyAt !== void 0) {
          earliestMs2 = Math.max(earliestMs2, op.materialReadyAt);
        }
        const start = earliestMs2;
        const outsideDurationHours = op.durationHours ?? calculateDurationHours({ ...op, priority: op.priority ?? void 0 });
        const end = earliestMs2 + outsideDurationHours * 36e5;
        placedEndByOperation.set(op.id, end);
        let outsideConflict = null;
        const outsideEndDate = businessDayFromMs(end, ctx.timeZone);
        if (jobDueDate && outsideEndDate > jobDueDate) {
          outsideConflict = composeLateConflict(outsideEndDate, jobDueDate, {
            kind: "outside-processing"
          });
        }
        selections.set(op.id, {
          workCenterId: op.workCenterId ?? null,
          priority: 0,
          placedStart: msToInstantIso(start),
          placedEnd: msToInstantIso(end),
          conflict: outsideConflict
        });
        continue;
      }
      const assignedWorkCenter = op.workCenterId && ctx.capacityByWorkCenter.has(op.workCenterId) ? op.workCenterId : null;
      let candidates = [];
      let noCandidate = null;
      if (!op.processId) {
        noCandidate = "No process set";
      } else {
        const sticky = startedOperationWorkCenter(op, ctx.capacityByWorkCenter);
        const pool = this.getWorkCentersForProcess(op.processId);
        candidates = sticky ? [sticky] : pool.length > 0 ? pool : assignedWorkCenter ? [assignedWorkCenter] : [];
        if (candidates.length === 0) {
          noCandidate = `No work centers found for process ${this.processNames.get(op.processId) ?? op.processId}`;
        }
      }
      let earliestMs = ctx.now;
      let dominantDepId = null;
      const waitsFor = runsNow(op) ? [] : depsByOperation.get(op.id) ?? [];
      for (const depId of waitsFor) {
        const depEnd = placedEndByOperation.get(depId);
        if (depEnd !== void 0 && depEnd > earliestMs) {
          earliestMs = depEnd;
          dominantDepId = depId;
        }
      }
      if (op.materialReadyAt !== void 0 && op.materialReadyAt > earliestMs) {
        earliestMs = op.materialReadyAt;
        dominantDepId = null;
      }
      const earliestStart = earliestMs;
      const horizonEnd = Math.min(
        earliestMs + ctx.horizonDays * 24 * 36e5,
        ctx.windowsEnd
      );
      const requirement = op.processId ? ctx.requirementByProcess.get(op.processId) ?? null : null;
      const members = requirement ? this.buildEligibleMembers(requirement, earliestStart, ctx) : null;
      const {
        setupHours,
        laborHours,
        machineHours,
        durationHours,
        attendedHours
      } = remainingWorkHours(op, ctx.operationsWithEvents.has(op.id));
      const teamComponents = { setupHours, laborHours, machineHours };
      let best = null;
      let firstConflict = null;
      if (noCandidate) {
        firstConflict = noCandidate;
      } else if (requirement && members && members.length === 0 && attendedHours > 0) {
        firstConflict = `No qualified operator for ${requirement.abilityName}`;
      } else {
        for (const wcId of candidates) {
          const capacity = ctx.capacityByWorkCenter.get(wcId);
          if (!capacity) continue;
          const people = peopleInfoForWorkCenter(ctx, wcId);
          let slot;
          let staffed = false;
          if (durationHours <= 0) {
            slot = {
              start: earliestStart,
              attendedEnd: earliestStart,
              end: earliestStart,
              segments: [],
              wait: null
            };
          } else if (requirement) {
            let result = null;
            const clockedIn = new Set(
              ctx.clockedInByOperation.get(op.id) ?? []
            );
            if (people || clockedIn.size > 0) {
              const peopleQualified = (members ?? []).flatMap((m) => {
                if (clockedIn.has(m.employeeId)) {
                  const windows2 = intersectWindows(m.windows, capacity.windows);
                  return windows2.length > 0 ? [{ employeeId: m.employeeId, windows: windows2 }] : [];
                }
                const dates = people?.memberPeopleDates.get(m.employeeId);
                if (!dates) return [];
                const windows = intersectWindows(
                  clipWindowsToStation(
                    m.windows,
                    wcId,
                    dates,
                    ctx.peopleBudgets.get(m.employeeId),
                    ctx.timeZone
                  ),
                  // A person can't run a closed machine — clip to its hours
                  capacity.windows
                );
                return windows.length > 0 ? [{ employeeId: m.employeeId, windows }] : [];
              });
              if (peopleQualified.length > 0) {
                const pass1 = allocateAttendedOperation({
                  attendedHours,
                  totalHours: durationHours,
                  earliestStart,
                  horizonEnd,
                  capacity,
                  members: peopleQualified,
                  busyByEmployee: ctx.reservationsByEmployee,
                  timeZone: ctx.timeZone,
                  team: teamComponents
                });
                if (!isConflict(pass1)) {
                  result = pass1;
                  staffed = true;
                }
              }
            }
            if (!result && ctx.requiresStaffing) {
              if (!firstConflict) {
                firstConflict = `No operator assigned for ${requirement.abilityName}`;
              }
              continue;
            }
            if (!result) {
              const relayMembers = (members ?? []).filter((m) => !ctx.assignmentsByEmployee.has(m.employeeId)).map((m) => ({
                employeeId: m.employeeId,
                windows: intersectWindows(m.windows, capacity.windows)
              }));
              if (relayMembers.length === 0 && attendedHours > 0) {
                if (!firstConflict) {
                  const assignedHere = (members ?? []).some(
                    (m) => people?.memberPeopleDates.has(m.employeeId)
                  );
                  firstConflict = composeNoFreeOperator(
                    requirement.abilityName,
                    members?.length ?? 0,
                    assignedHere
                  );
                }
                continue;
              }
              const pass2 = allocateAttendedOperation({
                attendedHours,
                totalHours: durationHours,
                earliestStart,
                horizonEnd,
                capacity,
                members: relayMembers,
                busyByEmployee: ctx.reservationsByEmployee,
                timeZone: ctx.timeZone
              });
              if (isConflict(pass2)) {
                if (!firstConflict) {
                  firstConflict = pass2.conflict;
                }
                continue;
              }
              result = pass2;
            }
            slot = result;
          } else {
            let result = null;
            if (people && attendedHours > 0) {
              const peopleMembers = [];
              for (const [employeeId, dates] of people.memberPeopleDates) {
                const windows = intersectWindows(
                  clipWindowsToStation(
                    ctx.windowsByEmployee.get(employeeId) ?? [],
                    wcId,
                    dates,
                    ctx.peopleBudgets.get(employeeId),
                    ctx.timeZone
                  ),
                  // A person can't run a closed machine — clip to its hours
                  capacity.windows
                );
                if (windows.length > 0) {
                  peopleMembers.push({ employeeId, windows });
                }
              }
              if (peopleMembers.length > 0) {
                const manned = allocateAttendedOperation({
                  attendedHours,
                  totalHours: durationHours,
                  earliestStart,
                  horizonEnd,
                  capacity,
                  members: peopleMembers,
                  busyByEmployee: ctx.reservationsByEmployee,
                  timeZone: ctx.timeZone,
                  team: teamComponents
                });
                if (!isConflict(manned)) {
                  result = manned;
                  staffed = true;
                }
              }
            }
            const lightsOut = capacity.workCenter.alwaysOn === true;
            if (!result && ctx.requiresStaffing && !lightsOut) {
              if (!firstConflict) {
                firstConflict = "No operator assigned";
              }
              continue;
            }
            if (!result) {
              const machineOnly = allocateOperation({
                durationHours,
                earliestStart,
                horizonEnd,
                capacity,
                timeZone: ctx.timeZone
              });
              if (isConflict(machineOnly)) {
                if (!firstConflict) {
                  firstConflict = machineOnly.conflict;
                }
                continue;
              }
              result = {
                start: machineOnly.start,
                attendedEnd: machineOnly.end,
                end: machineOnly.end,
                segments: [],
                wait: machineOnly.wait
              };
            }
            slot = result;
          }
          const reservedMs = capacity.reservations.reduce(
            (sum, r) => sum + (r.endAt - r.startAt),
            0
          );
          let better;
          if (!best) {
            better = true;
          } else if (slot.end !== best.slot.end) {
            better = slot.end < best.slot.end;
          } else {
            const isCurrent = wcId === op.workCenterId;
            const bestIsCurrent = best.wcId === op.workCenterId;
            better = isCurrent !== bestIsCurrent ? isCurrent : reservedMs < best.reservedMs;
          }
          if (better) {
            best = { wcId, slot, reservedMs, capacity, staffed };
          }
        }
      }
      if (best) {
        const { wcId, slot, capacity } = best;
        const waitedMs = slot.start - earliestMs;
        const cause = classifyLatePlacement({
          waitedMs,
          wait: slot.wait,
          dominantDep: dominantDepId ? { description: descriptionById.get(dominantDepId) ?? null } : null,
          staffed: best.staffed,
          startsWhenDependencyEnds: dominantDepId !== null && slot.start <= nextWorkingInstant(capacity.windows, earliestMs)
        });
        if (slot.end > slot.start) {
          capacity.reservations.push({ startAt: slot.start, endAt: slot.end });
        }
        this.plannedReservations.push({
          resourceKind: "WorkCenter",
          resourceId: wcId,
          operationId: op.id,
          startAt: slot.start,
          endAt: slot.end,
          earliestStartAt: earliestStart,
          scheduleNote: composePlacementNote(cause, waitedMs),
          workHours: durationHours
        });
        for (const segment of slot.segments) {
          const list = ctx.reservationsByEmployee.get(segment.employeeId) ?? [];
          list.push({ startAt: segment.startAt, endAt: segment.endAt });
          ctx.reservationsByEmployee.set(segment.employeeId, list);
          this.plannedReservations.push({
            resourceKind: "Employee",
            resourceId: segment.employeeId,
            operationId: op.id,
            startAt: segment.startAt,
            endAt: segment.endAt,
            workHours: (segment.endAt - segment.startAt) / 36e5
          });
        }
        placedEndByOperation.set(op.id, slot.end);
        let conflict = null;
        const placedEndDate = businessDayFromMs(slot.end, ctx.timeZone);
        if (jobDueDate && placedEndDate > jobDueDate) {
          conflict = composeLateConflict(placedEndDate, jobDueDate, cause);
        }
        selections.set(op.id, {
          workCenterId: wcId,
          priority: 0,
          placedStart: msToInstantIso(slot.start),
          placedEnd: msToInstantIso(slot.end),
          conflict
        });
      } else {
        let fallbackWc = null;
        let leastReserved = Infinity;
        for (const wcId of candidates) {
          const capacity = ctx.capacityByWorkCenter.get(wcId);
          if (!capacity) continue;
          const reservedMs = capacity.reservations.reduce(
            (sum, r) => sum + (r.endAt - r.startAt),
            0
          );
          if (reservedMs < leastReserved) {
            leastReserved = reservedMs;
            fallbackWc = wcId;
          }
        }
        const conflictReason = firstConflict ?? "No feasible capacity slot";
        let placeholderEndMs = null;
        if (durationHours > 0) {
          const windows = fallbackWc ? ctx.capacityByWorkCenter.get(fallbackWc)?.windows ?? [] : ctx.locationWindows;
          const placeholderStart = nextWorkingInstant(windows, earliestMs);
          const placeholderEnd = fallbackWc ? placeholderStart + durationHours * 36e5 : addWorkingTime(
            placeholderStart,
            durationHours * 36e5,
            windows
          ) ?? placeholderStart + durationHours * 36e5;
          placeholderEndMs = placeholderEnd;
          if (fallbackWc) {
            this.plannedReservations.push({
              resourceKind: "WorkCenter",
              resourceId: fallbackWc,
              operationId: op.id,
              startAt: placeholderStart,
              endAt: placeholderEnd,
              earliestStartAt: placeholderStart,
              scheduleNote: conflictReason,
              workHours: durationHours,
              isPlaceholder: true
            });
          }
          placedEndByOperation.set(op.id, placeholderEnd);
        } else {
          placedEndByOperation.set(op.id, earliestMs);
        }
        selections.set(op.id, {
          workCenterId: fallbackWc ?? op.workCenterId ?? null,
          priority: 0,
          // quote-lead-time reads `error` for an op with nowhere to run
          ...noCandidate ? { error: noCandidate } : {},
          // The job's finish counts it even with no marker to draw (no work
          // center), so a last op cannot drop out of the forecast.
          ...placeholderEndMs !== null ? { placeholderEnd: msToInstantIso(placeholderEndMs) } : {},
          conflict: conflictReason
        });
      }
    }
    return selections;
  }
  /**
   * Qualified people for the requirement, eligibility-checked as of the
   * operation's start (active, training complete, not expired). Their
   * cross-ability bookings live in ctx.reservationsByEmployee.
   */
  buildEligibleMembers(requirement, earliestStart, ctx) {
    const employees = ctx.employeesByAbility.get(requirement.abilityId) ?? [];
    return employees.filter((e) => isEligibleOperator(e, earliestStart, ctx.timeZone)).map((e) => ({
      employeeId: e.employeeId,
      windows: clipToQualification(e.windows, e.expiresAt, ctx.timeZone)
    })).filter((m) => m.windows.length > 0);
  }
};
function projectedFinishMs(selections, plannedReservations) {
  let finishMs = null;
  const bump = (ms) => {
    if (finishMs === null || ms > finishMs) finishMs = ms;
  };
  for (const selection of selections) {
    const end = selection.placedEnd ?? selection.placeholderEnd;
    if (end) bump(toInstantMs(end));
  }
  for (const p of plannedReservations) {
    if (p.endAt > p.startAt) bump(p.endAt);
  }
  return finishMs;
}

// ../../carbon-org/carbon/packages/planning/src/simulator/schedule.ts
var HORIZON_DAYS = 365;
function unitsDone(job2, stepId) {
  const done = Number(job2.quantityComplete?.[stepId]);
  return Number.isFinite(done) && done > 0 ? done : 0;
}
function operationsOf(job2, scenario) {
  const item = scenario.items.find((candidate) => candidate.id === job2.itemId);
  const operationQuantity = job2.quantity + (Number(job2.scrapQuantity) || 0);
  return (item?.routing ?? []).map((step, index) => {
    const quantityComplete = unitsDone(job2, step.id);
    return {
      id: `${job2.id}:${step.id}`,
      jobId: job2.id,
      jobMakeMethodId: job2.id,
      description: step.name,
      deadlineType: job2.deadlineType,
      processId: step.processId,
      workCenterId: null,
      operationOrder: step.order,
      operationType: "Process",
      operationQuantity,
      quantityComplete,
      setupTime: step.setupTime,
      setupUnit: step.setupUnit,
      laborTime: step.laborTime,
      laborUnit: step.laborUnit,
      machineTime: step.machineTime,
      machineUnit: step.machineUnit,
      status: quantityComplete > 0 ? "In Progress" : "Ready",
      order: index + 1
    };
  }).filter(
    (operation) => operation.quantityComplete < Math.max(operation.operationQuantity, 1)
  );
}
var abilityOf = (processId) => `ability:${processId}`;
function peopleBoard(scenario, range) {
  const { timeZone, now, rangeEnd, holidayDates, locationWindows } = range;
  const people = scenario.people ?? [];
  const known = new Set(people.map((person) => person.id));
  const stations = new Set(scenario.workCenters.map((center2) => center2.id));
  const rows = (scenario.assignments ?? []).filter((row) => known.has(row.personId) && stations.has(row.workCenterId)).map((row) => ({
    workCenterId: row.workCenterId,
    employeeId: row.personId,
    date: row.date,
    shiftId: null,
    hours: row.hours ?? null,
    overtimeHours: row.overtimeHours ?? 0
  }));
  const employeeIds = people.map((person) => person.id);
  const absences = buildAbsencesByEmployee(
    (scenario.absences ?? []).map((absence) => ({
      employeeId: absence.personId,
      date: absence.date,
      shiftId: null
    }))
  );
  const absentByEmployee = withHolidays(absences, employeeIds, holidayDates);
  const present = rows.filter(
    (row) => !absentByEmployee.get(row.employeeId)?.has(row.date)
  );
  const overtime = buildOvertimeByEmployee(present);
  const windowsByEmployee = /* @__PURE__ */ new Map();
  for (const person of people) {
    const own = person.shifts.length === 0 ? locationWindows : subtractDates(
      resolveLocationWindows({
        timezone: timeZone,
        locationShiftRows: person.shifts.map((shift2) => ({
          ...shift2,
          timezone: timeZone
        })),
        rangeStart: now,
        rangeEnd
      }),
      holidayDates,
      timeZone
    );
    const there = subtractAbsences(
      own,
      absences.get(person.id) ?? /* @__PURE__ */ new Set(),
      timeZone
    );
    const extra = overtime.get(person.id);
    windowsByEmployee.set(
      person.id,
      extra ? extendWindowsByOvertime(there, extra, timeZone) : there
    );
  }
  const employeesByAbility = /* @__PURE__ */ new Map();
  for (const person of people) {
    for (const processId of person.abilities) {
      const list = employeesByAbility.get(abilityOf(processId)) ?? [];
      list.push({
        employeeId: person.id,
        expiresAt: null,
        windows: windowsByEmployee.get(person.id) ?? []
      });
      employeesByAbility.set(abilityOf(processId), list);
    }
  }
  const peopleByWorkCenter = buildPeopleByWorkCenter(present);
  return {
    windowsByEmployee,
    employeesByAbility,
    peopleByWorkCenter,
    assignmentsByEmployee: buildAssignmentsByEmployee(peopleByWorkCenter),
    peopleBudgets: buildPeopleBudgets(present),
    reservationsByEmployee: /* @__PURE__ */ new Map(),
    requirementByProcess: new Map(
      scenario.processes.filter((process) => process.requiresAbility).map((process) => [
        process.id,
        { abilityId: abilityOf(process.id), abilityName: process.name }
      ])
    )
  };
}
function scheduleScenario(scenario) {
  const timeZone = scenario.timeZone || "UTC";
  const now = $fae977aafc393c5c$export$6b862160d295c8e(scenario.today).toDate(timeZone).getTime();
  const rangeEnd = now + (HORIZON_DAYS + 7) * DAY_MS;
  const holidayDates = new Set(scenario.holidays);
  const workCenters = scenario.workCenters.map((workCenter) => ({
    id: workCenter.id,
    alwaysOn: workCenter.alwaysOn,
    locationId: SCENARIO_LOCATION,
    timezone: timeZone
  }));
  const calendars2 = closeHolidays({
    windowsByWorkCenter: resolveWorkCenterWindows({
      workCenters,
      workCenterShiftRows: scenario.workCenters.flatMap(
        (workCenter) => workCenter.shifts.map((shift2) => ({
          ...shift2,
          workCenterId: workCenter.id,
          timezone: timeZone
        }))
      ),
      locationShiftRows: [],
      rangeStart: now,
      rangeEnd
    }),
    workCenters,
    holidayDates
  });
  const locationWindows = subtractDates(
    resolveLocationWindows({
      timezone: timeZone,
      locationShiftRows: [],
      rangeStart: now,
      rangeEnd
    }),
    holidayDates,
    timeZone
  );
  const { calendarHoursPerDay, workingDayTest } = calendarAdapters(
    { workCenterCalendars: calendars2, locationDefaultWindows: locationWindows },
    timeZone
  );
  const people = peopleBoard(scenario, {
    timeZone,
    now,
    rangeEnd,
    holidayDates,
    locationWindows
  });
  const pools = workCenterPools(
    scenario.processes.map((process) => ({
      id: process.id,
      name: process.name,
      workCenters: process.workCenterIds
    })),
    workCenters
  );
  const rows = scenario.jobs.map((job2, index) => ({
    job: job2,
    row: {
      ...job2,
      createdAt: $fae977aafc393c5c$export$6b862160d295c8e("2000-01-01").add({ days: index }).toString()
    }
  }));
  rows.sort((a, b) => jobOrder(a.row, b.row).order);
  const reservations = /* @__PURE__ */ new Map();
  const jobs = [];
  const placed = [];
  rows.forEach(({ job: job2, row }, sequence) => {
    const operations = operationsOf(job2, scenario);
    const scheduled = buildScheduledOperations(operations);
    const dependencies = [];
    for (const [operationId, dependsOn] of buildOperationDependencies(
      operations
    )) {
      for (const dependsOnId of dependsOn) {
        dependencies.push({ operationId, dependsOnId, jobId: job2.id });
      }
    }
    const dueDate = committedDueDate(job2);
    const needBy = computeNeedByDates({
      operations: [...scheduled.values()],
      graph: new DependencyGraphImpl(
        operations.map((operation) => ({
          id: operation.id,
          jobId: operation.jobId,
          processId: operation.processId
        })),
        dependencies
      ),
      jobDueDate: dueDate,
      calendarHoursPerDay,
      workingDayTest
    });
    const context = {
      capacityByWorkCenter: new Map(
        workCenters.map((workCenter) => [
          workCenter.id,
          {
            workCenter: { id: workCenter.id, alwaysOn: workCenter.alwaysOn },
            windows: calendars2.get(workCenter.id) ?? [],
            // the selector adds this job's own placements to the list
            reservations: [...reservations.get(workCenter.id) ?? []]
          }
        ])
      ),
      requirementByProcess: people.requirementByProcess,
      employeesByAbility: people.employeesByAbility,
      // one map for the run: a person booked by an earlier job stays booked
      reservationsByEmployee: people.reservationsByEmployee,
      dependencies,
      now,
      horizonDays: HORIZON_DAYS,
      windowsEnd: rangeEnd,
      peopleByWorkCenter: people.peopleByWorkCenter,
      assignmentsByEmployee: people.assignmentsByEmployee,
      requiresStaffing: scenario.requiresStaffing ?? false,
      peopleBudgets: people.peopleBudgets,
      windowsByEmployee: people.windowsByEmployee,
      locationWindows,
      clockedInByOperation: /* @__PURE__ */ new Map(),
      timeZone,
      // Setup is paid once: a started operation books only the work left.
      operationsWithEvents: new Set(
        operations.flatMap(
          (operation) => operation.id && (operation.quantityComplete ?? 0) > 0 ? [operation.id] : []
        )
      )
    };
    const selector = new WorkCenterSelector(pools);
    selector.setFiniteContext(context);
    const selections = selector.selectWorkCentersForOperations(
      [...scheduled.values()],
      { jobDueDate: dueDate }
    );
    const applied = applyWorkCenterSelections(scheduled, selections, timeZone);
    const planned = selector.getPlannedReservations();
    const reservationByOperation = new Map(
      planned.filter((reservation) => reservation.resourceKind === "WorkCenter").map((reservation) => [reservation.operationId, reservation])
    );
    for (const reservation of planned) {
      if (reservation.resourceKind !== "WorkCenter" || reservation.isPlaceholder || reservation.endAt <= reservation.startAt) {
        continue;
      }
      const list = reservations.get(reservation.resourceId) ?? [];
      list.push({
        startAt: reservation.startAt,
        endAt: reservation.endAt,
        readableJobId: job2.id
      });
      reservations.set(reservation.resourceId, list);
    }
    for (const operation of applied.values()) {
      const reservation = reservationByOperation.get(operation.id);
      const isPlaced = Boolean(reservation && !reservation.isPlaceholder);
      placed.push({
        job: job2,
        operation,
        view: {
          id: operation.id,
          jobId: job2.id,
          name: operation.description ?? operation.id,
          processId: operation.processId ?? "",
          workCenterId: isPlaced ? operation.workCenterId ?? null : null,
          start: isPlaced ? reservation.startAt : null,
          end: isPlaced ? reservation.endAt : null,
          // What is left to book, by the rule the placement itself uses.
          durationHours: remainingWorkHours(
            operation,
            context.operationsWithEvents.has(operation.id)
          ).durationHours,
          needBy: needBy.get(operation.id) ?? null,
          hasConflict: operation.hasConflict,
          conflictReason: operation.conflictReason,
          scheduleNote: reservation?.scheduleNote ?? null,
          operators: isPlaced ? [
            ...new Set(
              planned.filter(
                (booking) => booking.resourceKind === "Employee" && booking.operationId === operation.id
              ).map((booking) => booking.resourceId)
            )
          ].sort() : []
        }
      });
    }
    const finish = projectedFinishMs(selections.values(), planned);
    const finishDay = finish === null ? null : businessDayFromMs(finish, timeZone);
    const previous = rows[sequence - 1];
    jobs.push({
      jobId: job2.id,
      sequence,
      decidedBy: previous ? jobOrder(previous.row, row).rule : null,
      committedDueDate: dueDate,
      projectedFinish: finish,
      projectedFinishDay: finishDay,
      late: Boolean(dueDate && finishDay && finishDay > dueDate)
    });
  });
  const priorities = calculatePrioritiesByWorkCenter(
    placed.filter(({ view }) => view.workCenterId !== null).map(
      ({ job: job2, operation }) => toOperationWithJobInfo(operation, job2.priority, job2.deadlineType)
    )
  );
  const lastEnd = Math.max(
    now,
    ...jobs.map((job2) => job2.projectedFinish ?? now)
  );
  const displayEnd = Math.min(rangeEnd, lastEnd + 7 * DAY_MS);
  const openHours = {};
  for (const [workCenterId, windows] of calendars2) {
    openHours[workCenterId] = windows.filter((window) => window.start < displayEnd).map((window) => ({
      start: window.start,
      end: Math.min(window.end, displayEnd)
    }));
  }
  return {
    now,
    jobs,
    operations: placed.map(({ view }) => ({
      ...view,
      dispatchPriority: priorities.get(view.id) ?? null
    })),
    openHours,
    displayEnd
  };
}
export {
  MANUAL_POLICY,
  emptyScenario,
  findMission,
  missions,
  planScenario,
  plantDays,
  plantTime,
  releasePlannedOrder,
  sandboxScenario,
  scenarioItem,
  scheduleScenario
};
