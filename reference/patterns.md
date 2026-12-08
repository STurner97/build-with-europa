# Design patterns: the audit's catalogue

The 22 patterns of the standard catalogue, with the job each one does. `/europa audit`
([../actions/audit.md](../actions/audit.md)) looks for code doing that job by hand, or using the
pattern but breaking it. Findings name the pattern only.

**Use the form the language or framework already has.** Iterator is `IEnumerable` or a
generator, Observer is an event or a callback, Singleton is a DI singleton registration. A
hand-written version of something the platform provides is itself a finding.

| Pattern | The job, done by hand without it |
|---|---|
| **Creational** | |
| Factory Method | Callers decide which concrete class to construct, with the same condition each time |
| Abstract Factory | Families of related objects are created together, chosen by the same test in several places |
| Builder | An object is assembled in steps: long constructors, many optional parameters, half-built objects passed around |
| Prototype | Objects are copied field by field by hand |
| Singleton | One shared instance is managed by hand: static fields, null checks, locks |
| **Structural** | |
| Adapter | One interface's calls or data are converted to another's at every call site |
| Bridge | A class hierarchy multiplies along two independent dimensions |
| Composite | A tree of parts and wholes is walked with type checks |
| Decorator | The same behaviour (logging, caching, retries) is wrapped round calls in method after method |
| Facade | Callers repeat the same sequence of calls into a subsystem |
| Flyweight | Many objects carry identical state, duplicated in memory |
| Proxy | Callers do access checks, lazy loading or caching round an object themselves |
| **Behavioural** | |
| Chain of Responsibility | A long `if`/`else` runs checks in order, each handling the case or passing it on |
| Command | Actions to queue, log, undo or retry are passed round as strings or flags |
| Iterator | Callers walk a collection's internals by hand |
| Mediator | Many objects call each other directly, so none can change alone |
| Memento | An object's state is saved and restored by copying its fields from outside |
| Observer | Objects poll another for changes, or one method calls every interested party by name |
| State | Behaviour is chosen by a `switch` on a status field, repeated in several methods |
| Strategy | An algorithm is chosen in place by `if` or `switch` among interchangeable variants |
| Template Method | Several methods follow the same steps and differ in one or two |
| Visitor | Operations over a fixed set of types are done with type checks scattered across the code |
