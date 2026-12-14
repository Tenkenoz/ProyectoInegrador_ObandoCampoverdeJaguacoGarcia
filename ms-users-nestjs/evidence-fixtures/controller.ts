@Get("resource")
handle() {
  return this.drafts.loadForOwner(ref, session.userId);
}
