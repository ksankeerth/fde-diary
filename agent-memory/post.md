# Does your AI agent need a memory product? I checked 124 agents.

I kept seeing agents that use a memory product to keep state which a normal database table could also hold. In one of my own projects I went the other way, with a stateless agent which gets its context in every API call, and it worked fine. But most agent frameworks offer a memory solution now, and I had a doubt whether I was missing something that others already know.

So I went through 124 agents on GitHub, none of them coding agents, to see what other teams actually do.

If you are deciding whether to add agent memory, or someone is asking you to approve it, I hope this saves you some time. There is a table below you can use for the decision, and the full list of agents with links to the code.

Here is what I found:

- 61 of the 124 have no long-term memory that I could find.
- 63 have it, and 49 of those keep it mainly in their own database (32) or in files (17). The rest mostly use a vector index or an outside service.
- I found 14 of the 63 that use a separate memory product or library, or let you plug one in. For 12 of those 14 it is optional.

It doesn't prove that a database is better, because a team can also choose it just because it is already there. But it told me I wasn't missing something that everyone else was doing.

So before adding a memory product, I would first ask what the agent has to remember, and whether that information is already somewhere in our systems.

I'm not against agent memory solutions. I wanted to know when we really need one, and this is what I would use to decide now.

## When I would use agent memory

| Your situation | What I would try first | Why |
|---|---|---|
| Each request is separate | Stateless agent, no memory | There is nothing useful to carry to the next request |
| The history is short | Send the full history | It got the best score in AWS's test, 95.2% |
| The answer is already in a database or a document | Read it from there, for example with an MCP tool | A copy in memory can become old |
| The history is long and the agent has to find something in it | Search over the history | It was close to memory in the tests, or better |
| Search is not enough, or the token cost is too high | A memory solution | In AWS's test it used about 40% fewer tokens than keyword search |
| Facts keep changing and the agent has to know what is true now | A memory solution that handles updates, but test it first | Some did well in this and some did badly |
| The agent makes the same mistakes again and again | Save the lessons and let someone review them | It worked for GitHub in coding |

The numbers are explained below with links. The rest of the table is my own judgement.

## What I mean by agent memory

Many things are called memory, so let me use a small example. You go to the same supermarket almost every day and the shop owner knows you. One day you are about to pay and he asks whether you forgot the milk. Now assume there is a shopkeeper agent at the counter and we want it to do the same.

For the milk, it doesn't need agent memory. Your past bills are in the database, and a query can tell that you usually buy milk and it is not in the basket today. But say you told the agent last month that your daughter is allergic to nuts. There is probably no column for that in the billing system, and you expect the agent to remember it when you pick up a cake. This second one is what I call agent memory here.

I think some projects use a memory solution for the milk.

## Stateless doesn't mean it forgets everything

This was the part I had to get clear in my own head. In my stateless project each agent had one job, and the backend sent everything it needed with the request. If the agent should not pick the same item again, the backend sent the list of items it had already picked. Everything that had to last was in the database.

So the agent itself was stateless, but the whole system still remembered. Slack does something similar in their security investigation agents. They [don't pass the message history between the calls](https://slack.engineering/managing-context-in-long-run-agentic-applications/), and the agents share a journal and a timeline instead.

If your backend already knows what the agent needs, this is the simplest option I know, and it is easy to debug, because you can see exactly what was sent.

## Where the agents have memory

| Type of agent | Have memory |
|---|---|
| Workflow and agent platforms | 14 of 15 |
| Personal and work assistants | 13 of 15 |
| Data, BI and finance | 9 of 13 |
| Customer support and voice | 11 of 16 |
| IT operations and security | 6 of 15 |
| Research and knowledge | 4 of 18 |
| Inside business products like CRM and email | 3 of 14 |
| Health, legal, education and public sector | 3 of 18 |

For a personal assistant it makes sense, because the same person comes back every day. Inside a business product it is only 3 of 14. I can't say for sure why, but those products already have the data, and the agent can read it. [Twenty](https://github.com/twentyhq/twenty), an open-source CRM, is an example. I didn't find any agent memory in the code I read, and the agent works with the CRM records and the chat history.

It is also quite new. I could check the dates for 39 agents which existed before 2025 and have memory now. Only 6 of them had it at the beginning of 2025.

![How agent memory evolved from 2022 to 2026](assets/memory-evolution.png)

Some teams also went back to something simpler. Cherry Studio removed its automatic memory in version 2, because the setup was complex and the quality was ["not reliable enough"](https://github.com/CherryHQ/cherry-studio/issues/14250), and kept [notes in files](https://github.com/CherryHQ/cherry-studio/blob/main/docs/dev/references/memory/overview.md) for each agent. Tiger Data [built three memory systems](https://www.tigerdata.com/blog/we-built-three-memory-systems-most-expressive-wasnt-most-useful) for their Slack agent, and what they released at the end was a search library.

## What the tests say

The best result I found for memory is from GitHub. They tested their Copilot coding agent with real users, and [90% of the pull requests were merged with memory, against 83% without](https://github.blog/ai-and-ml/github-copilot/building-an-agentic-memory-system-for-github-copilot/). What it remembers there are lessons about the code, and it checks them against the code before using them. I couldn't find a similar test for customer support or sales.

Against search, the difference is smaller. AWS [tested its own memory](https://aws.amazon.com/blogs/big-data/introducing-amazon-opensearch-memory-persistent-memory-for-ai-agents/) and got 93.0%, where keyword search got 88.6% and the full history got 95.2%, with one run each. This is one benchmark from one vendor, so I wouldn't take it as a general rule for memory or for search. Another study [compared 11 memory systems](https://arxiv.org/abs/2610.34073) with a normal RAG over the original conversations, using 3 benchmarks and 3 models. By my count from their results table, RAG scored higher in 90 of 99 comparisons when it could search twice, and in 75 of 99 when it searched only once. Mem0 and Zep were not part of that comparison.

It is different when facts change over time. In [a study of 12 memory systems](https://arxiv.org/abs/2606.24775), Zep scored 44.4 on updated facts where the full history scored 20.0. Mem0 scored 15.6 in the same test, so you can't assume every memory solution is good at this.

What I couldn't find is a test comparing a memory solution with a plain database table which has the same facts. That was the question I started with, and it is still open.

## Who can read the memory

I think this part doesn't get enough attention. Say your neighbour comes to the same counter and asks the agent what cake to buy for your daughter. Should it mention the allergy? You may be fine with it or not, but somebody has to decide that when the agent is built.

It has happened in a real project. In OpenContracts, which is for legal documents, private chats were summarised into one shared memory, and other users' agents could read it. The only thing stopping it was a prompt. They [fixed it and wrote about it openly](https://github.com/Open-Source-Legal/OpenContracts/blob/main/changelog.d/per-user-corpus-memory.security.md), which I respect.

Many databases can already check which user can see which row. The difficult part is knowing who the user really is, because the agent is calling on behalf of someone. Most of the memory solutions I looked at filter by an ID, and they trust the caller to send the right one. So one mistake in the agent can open another person's memory. Before going live I would check these:

1. The user ID comes from the login, and the model can't change it.
2. Access is checked where the memory is stored. A prompt is not enough.
3. Users can see, correct and delete what is stored about them.
4. Deleting a conversation also deletes the notes made from it. In some products [you have to do that separately](https://redis.io/docs/latest/develop/ai/context-engine/agent-memory/).

## Back to my doubt

For my own project I'm comfortable with the stateless design. Whether a memory product does better than a normal table for the same facts, I can't say, because I couldn't find anyone who published that comparison.

Next time someone suggests agent memory, I will ask which number it should improve. If there is no clear answer, for me it doesn't make sense to explore agent memory solutions. If there is one, I would try search over the data we already have, and then see what memory adds on top of it.

If you have measured what memory improved in your production agent, I would really like to hear it.

## How I chose and checked the agents

This is not a random sample. I looked for open or source-available projects in the eight areas in the table above, 13 to 18 in each, and preferred the ones with a company, a foundation or an established community behind them. I use the word agent in a wide sense here, so assistants, voice bots and platforms for building agents are included. I left out coding agents, because I wanted to see business and general use.

I counted something as long-term memory only if it is carried from one session to another. Chat history within a session, document search and knowledge that an admin writes by hand are not counted. Most of the 63 keep notes or facts from earlier use. 7 of them are weaker cases, for example they only carry saved values or old chats, or I couldn't confirm how it works. If I leave those out, 56 have memory, and 43 of the 56 keep it in their own database or in files, so the picture doesn't change. If an agent uses more than one kind of storage, I counted it once, by the main one.

I marked 78 of the 124 as mature, which means there is an organisation or a community behind it and some outside evidence that it is used, like commercial support. The picture is similar if I take only those. 39 of the 78 have memory, 31 of those 39 keep it mainly in their own database or in files, and 9 use a memory product or let you plug one in.

I used AI tools to go through this much code. I read code and documents and didn't run the agents, so "no memory found" means I didn't find it in what I read. The [full list](assets/agents-124.csv) has a link to the code or document behind each one. It was made in December 2026, and commercial products may look different. If you find a mistake, please tell me and I will correct it.
