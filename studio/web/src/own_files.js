// The owner's own files a project keeps: pictures (.png, .jpg) and screen recordings (.mp4).

// Say whether a file is a screen recording (an .mp4) rather than a picture.
export function isRecordingFile(fileName) {
  return fileName.toLowerCase().endsWith(".mp4");
}
