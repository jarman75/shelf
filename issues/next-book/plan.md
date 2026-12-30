# `shelf next`

The new subcommand is `next`. It takes no arguments. Run it with
`python -m shelf next` from the project root or `shelf next` after installation.

## 1. My rule

If a book is currently being read, do not recommend another one.
Otherwise, consider only books on the "to-read" list, including books
already read before (a reread is still a candidate).
Choose the oldest one by added_at; on a tie, the lowest ID.
If there is no "to-read" book, say so and suggest adding one.

## 2. The alternative I rejected

I considered excluding books already read before, but rejected it:
if she put a book back on "to-read", she wants to reread it, so
excluding it would hide exactly the book she asked for again.
On a tie I also rejected the higher ID: the lowest ID is the one
that entered the shelf first, consistent with "oldest first".

## 3. What it should answer (written before building)

With the reader's shelf, today, while she is reading #2 "Kindred":
no recommendation; finish "Kindred" first.
After finishing #2 "Kindred": #5 "A Wizard of Earthsea".
After finishing #5 "A Wizard of Earthsea": #6 "I, Robot".
After finishing #6 "I, Robot": #7 "A Psalm for the Wild-Built".

## 4. What came out

```powershell
PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> $env:SHELF_PATH = ".\tmp\next-book.json"
PS D:\cursos\agenticengineeracademy.ai\code\shelf-next>

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf next
Finish #2 Kindred first.

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf finish 2
Finished #2 [done] Kindred by Octavia E. Butler

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf next
#5 [to-read] A Wizard of Earthsea by Ursula K. Le Guin

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf finish 5
Finished #5 [done] A Wizard of Earthsea by Ursula K. Le Guin

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf next
#6 [to-read] I, Robot by Isaac Asimov

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf finish 6
Finished #6 [done] I, Robot by Isaac Asimov

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next> python -m shelf next
#7 [to-read] A Psalm for the Wild-Built by Becky Chambers

PS D:\cursos\agenticengineeracademy.ai\code\shelf-next>
```
