<!-- What changes and why. -->

## Para el grupo

<!-- What the bot tells the group when this version goes out, in Spanish, one or two
sentences. Leave it empty if they would not notice: it then counts as a change
"por dentro". Example: Ya podéis votar quién es más probable que… con /quien. -->

## Checks

- [ ] `make check` passes
- [ ] Tried on the test bot (`gh workflow run try.yml --ref <branch>`), if it changes what the bot says or does
- [ ] Nothing about a real group: no names, ids or messages
- [ ] If it jokes about people, it honours `/bromas off`, `/veto` and `/forget`
- [ ] If it stores something, `/privacidad` says so
