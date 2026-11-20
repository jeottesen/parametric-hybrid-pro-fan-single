# How this started and how it got to v0

This is how a free printer turned into simulations and an automated design search for a part-cooling fan duct. I find that gloriously silly: the kind of modelling people do for aircraft, pointed at a niche printer from 2016. It has also been a lot of fun.

One thing up front: I did not write any of the code. Claude did, on my old gaming PC with containers, and I directed, validated and reviewed. The words are explained in the [glossary](GLOSSARY.md).

## The printer that came with the filament

I got a couple of tubs of filament cheap, and a free printer came with them. The filament cost more than the printer would sell for, if it sold at all. It is my first printer. I liked that it is open source, and my girlfriend is getting a degree in product design and uses 3D printers at work, so we wanted one of our own anyway.

The previous owner said it had run solidly for about 5 years, and for little statues and figures that was true. But anything with real tolerances, like print-in-place fidgets, fused. I was not happy with the bed levelling either. That is another story, though, and not what this fan silliness is about.

## A melted duct and a worse one

The printer is a BigBox with a Hybrid printhead: one E3D V6 nozzle and a 4020 blower pushing air through a printed duct onto the plastic the nozzle just laid down. The previous owner melted the stock duct against the heat block and swapped in a semicircular shroud, the [semicircular alternative duct](GLOSSARY.md). Over the years that one has melted and warped too. When I did the water test on it, it was not doing much of anything near the nozzle.

![the printhead around the duct](images/glossary/g1_assembly.png)

*The printhead as it is modelled today: blower on the right, nozzle on the left, and the duct (orange) joining them.*

The printer works alright for most things, but the bridges are bad, it strings, and print-in-place parts fuse more often than not. I had calibrated the heck out of it and even moved it from a ten-year-old prebuilt Marlin to Klipper, mainly to get pressure advance and the bed mesh working. It prints pretty well, but print-in-place parts still fuse or come out tight and unreliable. So I started looking at cooling.

## Rebuilding a manual nobody kept

First I went looking for the stock fan model online. That turned into a rabbit hole: rebuilding the manual from the Internet Archive and matching the mess of manufacturer step files to actual part names, with Claude doing the sorting. Claude was already running on my old gaming PC for things like that. The result is [here](https://github.com/jeottesen/e3d-big-box-manual-rebuild).

After scouring every model, I found there is no single-nozzle Hybrid Pro fan shroud in there. I still own the old melted one, so they must have made it and forgot to include it. I did find the semicircular one that is on the printer now.

## A fan project on the side

While the manual rebuild was still going, I started on the fan. First I wondered whether I could just print a mount from the HeroMe project, but my printer is too niche for that to work. So I had Claude try airflow simulations instead. I have been watching my girlfriend learn CAD and absorbing some by proxy, so I had ideas about how to go about it. She could probably have made me a duct, but she is swamped with school, and she has not learned fluid simulation yet.

As a software dev, I like parametric models and code CAD. When I read up on it, I saw that code CAD can be searched with simulations and can make shapes that are hard in traditional CAD. I was not there yet, and I have never learned CAD software and still do not really want to.

## Measuring the stock parts

Alongside the manual work, I had Claude build assemblies of the stock parts, through lots of trial and error and many renders. It took a while, but they ended up close enough: the fan on its mount, the mount, the stock duct and the shroud, each checked for clashes with the hot end and the bed. Claude also cut the stock duct into slices to see how it splits the air.

![cross-sections of the stock duct](../designs/single_exit_v1/history/stock_and_pro_analysis/stock_cross_sections.png)

*Slices of the stock duct, from the blower end (top left) to the mouth: one passage splits into several, and the exit is small.*

## The simulator that was home-made

Then I had it run simulations. The results looked good but took forever. I was validating its work and rebuilding the manual at the same time, and eventually I discovered that Claude had rolled its own airflow solver, a lattice-Boltzmann one. A second library it tried diverged on the first real duct, and nobody found out why.

After weighing several options we landed on OpenLB. It agreed with the home-made solver to within about 20 % on the stock mount, which was enough to trust it for ranking designs. Before OpenLB I would let a run go for an hour or two, and it would often run out of memory and take down the Claude service on the dev box with it. That is why there is an old guard script mentioned here and there, and why Claude now runs as a Podman quadlet and every heavy job in its own container: changes to the dev box that this project forced. With OpenLB a run went from an hour plus to 20 minutes or less, about what the CPU runs take today.

## The fan mistake

Claude's first fan was wrong. It pushed air in at the duct entry at the fan's nominal flow, and real fans do not do that, because they push less when the duct pushes back. We fixed it by modelling the fan from its pressure-flow curve, and later modelled the blower's own outlet tube too. Anything from before that fix is out of date.

## Splitting the duct off the mount

Next I had Claude start on the parametric design. It split the duct off the mount, then built a parametric, single-duct version based on the dual Hybrid Pro duct. Then we let it loose on a searcher. I was careful this time and told it to go and get one instead of writing its own, and we settled on Optuna.

The dual duct has a fin to direct the flow, and so does my melted physical one. The search shifted that fin until it was gone. I think that happened in the 60-trial search, but that search was never recorded in git, so there is no telling for sure. I still think the judgement was right: the fin was not necessary, even though those runs were flawed.

## Trials that tested nothing

Flawed is the right word. Four days after that overnight search, we found that 30 of its 56 completed trials had run without the duct in the simulation. The solver had cheerfully simulated an empty box and reported poor cooling. The best designs were rerun properly and held up, but the statistics of that search were worthless. There is a guard now that stops a run whose duct has gone missing.

## The fold

Two later batches of results looked great, and then a design review found that the duct surface folded over itself at the flange, so the simulated duct was not the one we meant. Everything was rerun on fold-free ducts. The gains were still there, just smaller.

Along the way Claude also made a test surface, a cone under the nozzle, because a flat bed is a poor stand-in for a print that rises. Most randomly drawn paths fold, which is the whole reason this mattered.

![paths that fold and paths that do not](images/paths/p3_folded_and_not.png)

*Four thousand randomly drawn paths: green ones are fold-free, red ones fold, and most of them fold. Oops.*

## The first full search

After the fix, the search was rewritten so that a trial that folds, clashes or fails a fit check is thrown out before any simulation is spent on it. The first full search ran 55 trials. Its best score came early, from one of the hand-tuned starting designs, and nothing later beat it by more than the noise. So after all that, the search mostly confirmed the direction instead of finding a new one. After trial and error and error and error, that was the duct.

![the best score as the search went on](images/search/s5_progress.png)

*The best score so far (the black line) shoots up in the first few trials and then just sits there.*

## Hot garbage, then standards

Then I had Claude upload the code to a private git repo and I took a look. It was hot garbage: unreadable, with functions taking something like 20 parameters and a million scripts doing who knows what. I certainly could not run it myself.

So I gave the agent standards. I put a pile of stuff about clean code, tests, pipelines and readability in its system instructions. Then the great cleanup began, along with the GPU runs.

## The GPU and double precision

The GPU ran the reference duct about 5 times faster, with totals within 1 %. The per-sector numbers were a different story. In single precision they scattered by up to 15 % between the CPU and the card. The scatter came from the CPU's vector code, not the card, and double precision removed it, so double is the default now.

## What the analysis said about v0

With the tools in place, we analysed the duct itself: where the air should leave, how the mouth is shaped, which paths fold, and whether the air clings to the curved roof (not noticeably). The big finding is that aim beats almost everything else. The mouth also cannot face left in the current setup.

![speed in the plane through the nozzle for three ducts](images/airflow/01_plane_yz_nozzle.png)

*The v0 duct (left) sends a strong jet down to the nozzle; the stock duct (middle) and the semicircular alternative (right) do not reach it as well.*

In the airflow comparison, the best v0 duct still puts more air under the nozzle than the stock duct or the semicircular one. So v0 answers the question the project started with, and it has known weak points. The list is in [V0_FINDINGS.md](V0_FINDINGS.md).

## What comes next

Having analysed it, I came up with a better plan than what v0 turned into, and we will try that in v1. Early on I also suggested splitting the duct and blowing on both sides, from the left and the right. I saw a duct like that online for a different printer and thought it looked pretty good. I never got the single duct working the way I wanted. That idea is still in the future, but I think v1 has a better chance of getting there.
