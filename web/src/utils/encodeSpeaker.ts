export function encodeSpeakerIds(speakers: string[]): number[] {
  const speakerMap = new Map<string, number>();

  return speakers.map((speaker) => {
    let id = speakerMap.get(speaker);
    if (id === undefined) {
      id = speakerMap.size;
      speakerMap.set(speaker, id);
    }
    return id;
  });
}
