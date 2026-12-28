// SPDX-License-Identifier: AGPL-3.0-only

/** Takes a part of the screen that has slid away out of reach of the mouse and keyboard. */
export const away = (gone: boolean): Record<string, string> => (gone ? { inert: "" } : {});
