import prompts, jobs_paint
JOBS = {("front_" + r): prompts.front(r) for r in prompts.RIDERS}
JOBS.update(jobs_paint.JOBS)
