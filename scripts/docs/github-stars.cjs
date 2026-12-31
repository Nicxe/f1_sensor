const fallback = require('../../src/data/github-stars.json');
module.exports = function githubStars() {
  return {
    name: 'f1-github-stars',
    async loadContent() {
      try {
        const response = await fetch('https://api.github.com/repos/Nicxe/f1_sensor', {signal: AbortSignal.timeout(4000)});
        if (!response.ok) throw new Error('GitHub unavailable');
        const {stargazers_count: count} = await response.json();
        if (!Number.isSafeInteger(count) || count < 0) throw new Error('Invalid count');
        return {count, checkedAt: new Date().toISOString()};
      } catch { return fallback; }
    },
    async contentLoaded({content, actions}) { actions.setGlobalData(content); },
  };
};
