// Crops a chosen picture to a small square before upload, so it stays a few kilobytes.
// Redrawing it also drops hidden details such as where the photo was taken.
export async function shrinkPhoto(file, size = 192) {
  const picture = await createImageBitmap(file);
  const side = Math.min(picture.width, picture.height);
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = size;
  canvas.getContext("2d").drawImage(picture,
    (picture.width - side) / 2, (picture.height - side) / 2, side, side, 0, 0, size, size);
  return canvas.toDataURL("image/jpeg", 0.85);
}
