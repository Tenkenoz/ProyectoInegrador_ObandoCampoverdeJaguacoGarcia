@Get("resource")
handle() {
  return this.drafts.load(ref);
}
