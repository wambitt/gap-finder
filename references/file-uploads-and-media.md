# File uploads and media handling

- Size, type (by content, not just extension), and count limits enforced server-side
- Direct-to-storage uploads with signed URLs for large files; resumable/chunked uploads
- Virus/malware scanning where untrusted users upload
- Filename sanitization; random storage names; no path traversal; storage outside webroot
- Image processing: resize, strip EXIF/GPS, thumbnails, format conversion; decompression-bomb limits
- Video/audio: transcoding queue, streaming (HLS), captions, poster images
- Access control on files (signed, expiring URLs for private content); correct Content-Type and Content-Disposition
- CDN and cache headers; cache-busting
- Orphan cleanup when parent record is deleted; quotas and usage display
- Progress, cancel, retry in the UI; drag-and-drop; paste from clipboard; accessibility of the control
- Metadata stored (owner, size, hash, mime, created); dedupe by hash if useful
- Backup/lifecycle rules on the bucket
