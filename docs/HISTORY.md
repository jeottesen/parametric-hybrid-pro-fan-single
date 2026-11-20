# How this started and how it got to v0

## Prints that fuse and sag

The first thing I noticed was that anything with a real tolerance failed. Small figures came out fine, but print-in-place fidget toys, the kind where a hinge or a ring has to come free once the print is done, fused together more often than not. Bridges sagged, and the prints were stringy. I calibrated the printer thoroughly and moved it from its ten-year-old prebuilt Marlin firmware to Klipper, mainly to get pressure advance and a bed mesh that actually worked. The prints got better, but the fused parts, the sagging bridges and the strings stayed.

Those three symptoms are the classic signs of weak part cooling: plastic that stays soft for too long droops across a gap and sticks to whatever it touches. The duct on my printhead made that easy to believe. It is a semicircular third-party shroud that the previous owner fitted after melting the stock duct against the heater block, and over the years it has melted and warped as well. When I ran water through it to see where the air would go, almost nothing reached the area around the nozzle.

## A free printer and a missing part

The printer is an E3D BigBox Hybrid Pro from 2016, and it came free with a couple of tubs of filament I bought cheaply; the filament was worth more than the printer would have sold for. It is my first printer, and I liked that it is open source. My girlfriend is studying product design and uses 3D printers at work, so we wanted one at home anyway. The previous owner had run it for about five years, mostly for small figures, and for those it worked well.

My first idea was simply to print a new stock duct, so I went looking for a model of it. That turned into a bigger job than I expected: rebuilding the printer's manual from the Internet Archive and matching the manufacturer's loose STEP files to the part names in it. Claude, an AI agent, was already running on my old gaming PC, which I use as a dev box, and it did most of that sorting. The result is in [this repository](https://github.com/jeottesen/e3d-big-box-manual-rebuild). After going through every model, though, there was no shroud for the single-nozzle Hybrid Pro. One certainly existed, since I still have the melted original, but it was never included with the files. The semicircular shroud that is fitted now was there, which did not help much. I also looked at the HeroMe project, a popular family of fan ducts and mounts, but this printer is too niche for it to fit.

## Letting the computer design it

With no model to print, I started wondering whether I could design a duct with airflow simulation, and that work ran alongside the manual rebuild. Watching my girlfriend learn CAD had taught me some of its ideas second-hand. She could probably have made me a duct, but she is busy with school and has not learned fluid simulation yet. As a software developer I like parametric models and code CAD, where a shape is a program with a few numbers going in. What caught my attention was that code CAD can be paired with simulation to search for a design automatically, and that it can make curved, complicated shapes that are awkward to draw by hand.

I have never learned CAD software and do not particularly want to, so from here on Claude did all of the modelling and wrote all of the code, while I directed the work and checked what came back. The words used in the rest of this page are explained in the [glossary](GLOSSARY.md). The first step was getting the printhead itself into the computer. Claude assembled the stock parts through a lot of trial and error, rendering each attempt so I could compare it with the real thing, until the assembly was close enough and nothing clashed. It then cut the stock duct into slices to see how it divides the air from the blower.

![cross-sections of the stock duct](../designs/single_exit_v1/history/stock_and_pro_analysis/stock_cross_sections.png)

*Slices through the stock duct, from the blower end to the mouth, where one passage splits into several smaller ones.*

## Simulations that brought down the dev box

The first simulations took a very long time to come back, and it was a while before I found out why: Claude had written its own lattice-Boltzmann solver, the kind of airflow code that models the air one small cube at a time. A run took an hour or two and often ran out of memory, and when it did, it took the Claude service on the dev box down with it. That episode changed the machine for good. It is why an old guard script turns up in the history, why heavy jobs now run in their own Podman containers with fixed limits, and why Claude itself now runs as a Podman quadlet.

The fix for the solver was to stop writing one. Another solver library that Claude tried diverged, and after comparing the options we chose OpenLB. A run that had taken over an hour now took 20 minutes or less, and on the stock mount the two solvers agreed within about 20 %. The fan was the next thing to get right. At first the simulation pushed air into the duct at the fan's rated flow, which a real fan cannot do once the duct pushes back, so we switched to modelling the fan from its pressure-flow curve and later added the blower's outlet as well.

## A duct made of numbers

Once the simulation could be trusted, Claude split the duct off the mount and built a parametric single-nozzle duct, starting from the stock dual-nozzle one. A design became a short list of numbers, and the program turned those numbers into a solid with an outer shell and an air passage inside it.

![the outer shell and the air passage of a parametric duct](images/builder/06_solid.png)

*One duct as the program builds it: the printed shell on the left and the air passage inside it on the right.*

Something then had to choose the numbers. Having learned from the solver, I asked Claude to use an existing optimiser rather than write its own, and we settled on Optuna. We ran the search several times, and each round changed the design a little and sharpened what we were asking it to solve for. The stock dual duct has a fin inside that steers the air, and so does my melted original, but over these rounds the fin drifted until it was gone. I think it disappeared in an early overnight run of about 60 trials that never got fully recorded, and I still think dropping it was right. That same run turned out to be flawed, because about half of its trials had been simulated without the duct in place.

Later rounds fixed problems like that one by one. A design review found that in some batches the duct's surface folded over itself near the flange, so those batches were rerun once the builder was fixed. Claude also swapped the flat bed under the nozzle for a cone, because a real print rises towards the nozzle as it is built. By the first full search with the rewritten pipeline, designs that folded or clashed were thrown out before any simulation was spent on them. That search ran about 55 trials, and its best result landed close to a design we had tuned by hand, so it confirmed the direction rather than finding a new one.

![the best score as the search went on](images/search/s5_progress.png)

*The best score climbs in the first few trials and then stays level for the rest of the search.*

## Tidying up before looking closer

At that point I had Claude push the code to a private repository so I could read it, and it was unreadable. Functions took around 20 parameters, many scripts had no obvious purpose, and I could not have run any of it myself. So I wrote engineering standards into Claude's instructions, covering clean code, tests, pipelines and readability, and the big cleanup began. The solver moved to the graphics card during the same stretch, which made it about 5 times faster with totals within 1 % of the processor runs. Single precision scattered some of the smaller values by up to 15 %, which turned out to come from the processor's vector code rather than the graphics card, so double precision is now the default.

## What v0 turned out to be

With tools I could finally trust, we went back and analysed the duct the searches had produced, which I now call v0: its mouth, its path and its airflow.

![the printhead with the v0 duct in orange](images/glossary/g1_assembly.png)

*The printhead as it is modelled today, with the blower on the right, the nozzle on the left and the v0 duct in orange joining them.*

The biggest lesson was that the aim of the jet matters more than anything else, more than how close the mouth sits to the nozzle. We also found that, the way the duct is built now, its mouth cannot turn to face left. While reading duct design guidelines I had come across the Coanda effect, where a jet clings to a nearby curved surface, so I had Claude look for it: in v0 the air does not noticeably cling to the curved roof of the mouth. In the simulated comparison, v0 puts more air under the nozzle than either the stock duct or the semicircular one.

![air speed in a side section through the nozzle for three ducts](images/airflow/01_plane_yz_nozzle.png)

*The v0 duct sends a strong jet straight under the nozzle tip, while the air from the stock and semicircular ducts arrives low and weak or hits the side of the cone.*

That comparison is only a simulation, and the setup was the one v0 had been searched for, so it favours v0. The results and their limits are in [V0_FINDINGS.md](V0_FINDINGS.md).

## Where it goes next

The analysis gave me a better plan than what v0 turned out to be, and that plan is v1. An early idea was a split duct that blows from both the left and the right, inspired by a duct I had seen online for a different printer. The single duct never got to where I wanted it, so the split duct is still a future idea, but I think v1 gives it a much better chance.

No duct has been printed yet, and everything so far is simulated. Looking back, it is a little funny to point the kind of simulation and design search used for aircraft parts at a fan duct for a 2016 printer, but getting here has been a lot of fun.
