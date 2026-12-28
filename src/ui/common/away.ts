// SPDX-License-Identifier: AGPL-3.0-only

export const away = (gone: boolean): Record<string, string> => (gone ? { inert: "" } : {});
