# How this started and how it got to v0

## The problem

My printer, an old E3D BigBox Hybrid Pro, has been having trouble. It prints small figures all right, but anything that needs tolerance, like print-in-place fidget toys, usually fuses. Bridges sag and prints are stringy. I had already calibrated it thoroughly and moved it from its ten-year-old prebuilt Marlin firmware to Klipper, mainly for pressure advance and a working bed mesh, so the part cooling was the obvious suspect. The duct on it is a semicircular third-party shroud that the previous owner fitted after melting the stock duct against the heater block, and over the years it has warped as well. When I tested it with water, almost no air reached the area around the nozzle.

![the printhead around the duct](images/glossary/g1_assembly.png)

*The printhead as it is modelled today, with the blower on the right, the nozzle on the left and the duct in orange joining them.*

## How I got the printer

I bought a couple of tubs of filament cheaply, and the printer came with them. The filament was worth more than the printer would have sold for. It is my first printer, and I liked that it is open source. My girlfriend is studying product design and uses 3D printers at work, and she wanted one at home anyway. The previous owner had run it for about five years, mostly printing small figures, and for those it worked well.

## Looking for a replacement duct

I started by looking online for a model of the stock fan duct. That turned into rebuilding the manual from the Internet Archive and matching the manufacturer's STEP files to the part names in it. Claude did the sorting, since it was already running on the dev box for jobs like that. The result is in [this repository](https://github.com/jeottesen/e3d-big-box-manual-rebuild).

The files contain no shroud for the single-nozzle Hybrid Pro. I still have the melted original, so one did exist. The files do include the semicircular shroud that is fitted now. I also considered the HeroMe project, but it would not fit this printer.

## Trying simulation instead

While the manual rebuild was still going, I started looking at airflow simulation. Watching my girlfriend learn CAD had taught me some of its ideas. She could have made me a duct, but she is busy with school and has not learned fluid simulation.

As a software developer, I like parametric models and code CAD. Code CAD can be paired with simulations to search for designs, and it can make shapes that are hard to model in traditional CAD. I have never learned CAD software and do not want to, so Claude, an AI agent, did the modelling and wrote all of the code, and I directed the work and checked the results. The terms used from here on are explained in the [glossary](GLOSSARY.md).

Claude built assemblies of the stock parts through a lot of trial and error and many renders, until they were close enough to the real printhead. It checked them for clashes, and it cut the stock duct into slices to see how it divides the air.

![cross-sections of the stock duct](../designs/single_exit_v1/history/stock_and_pro_analysis/stock_cross_sections.png)

*Slices of the stock duct from the blower end to the mouth, showing one passage dividing into several.*

## Getting the simulation right

The first simulation results took a very long time to arrive. I later found that Claude had written its own lattice-Boltzmann solver. Runs of an hour or two often ran out of memory and took the Claude Remote Control service on the dev box down with them. That is why an old guard script appears in the history, why heavy jobs now run in Podman containers, and why Claude itself now runs as a Podman quadlet. These are changes the project forced on the dev box.

Another solver library that Claude tried diverged. After evaluating the options, we chose OpenLB. A run that took over an hour with the home-made solver took 20 minutes or less, and on the stock mount the two agreed within about 20 %.

The fan model was also wrong at first. It pushed air into the duct at the fan's nominal flow, which a real fan does not do when the duct pushes back. We fixed that by modelling the fan from its pressure-flow curve, and later included the blower's outlet as well.

## A parametric duct and the first searches

Claude then split the duct off the mount and built a parametric single-duct version based on the stock dual duct. For the search I had Claude use an existing optimiser instead of writing one, and we settled on Optuna.

We ran the search several times. Each time the design was adjusted and the goal refined as I worked out what we should be solving for. The stock dual duct has a fin that directs the flow, and so does the melted original. Over these searches the fin shifted until it was gone. I think that happened in an early overnight run of about 60 trials, which was never fully recorded, and I still think dropping the fin was right. That run also turned out to be flawed: about half of its trials had been simulated without the duct in place.

A design review later found that the duct surface folded over itself at the flange in some batches. Those batches were rerun once the builder was fixed. Claude also replaced the flat bed as the test surface with a cone under the nozzle, because a print rises as it is built.

![paths that fold and paths that do not](images/paths/p3_folded_and_not.png)

*Four thousand randomly drawn paths, with fold-free paths in green and folded ones in red.*

The first full search with the rewritten pipeline rejected folded or clashing designs before simulating them. It ran about 55 trials. Its best result was close to a hand-tuned starting design, so the search confirmed the direction instead of finding a new one.

![the best score as the search went on](images/search/s5_progress.png)

*The best score so far rises in the first few trials and then stays level.*

## Cleaning up the code

I had Claude push the code to a private repository and then looked through it. It was unreadable. Functions took about 20 parameters, and many scripts had no clear purpose. I could not run it myself.

I wrote engineering standards into Claude's instructions covering clean code, tests, pipelines and readability, and the large cleanup began. At the same time we moved the solver to the GPU, which was about 5 times faster, with totals within 1 %. In single precision the per-sector values scattered by up to 15 %. The scatter came from the CPU's vector code, not from the GPU, and double precision removed it, so double precision is now the default.

## What the analysis said about v0

With the tools in place, we analysed the mouth of the duct, its path and its airflow. The main finding was that the aim of the jet matters more than anything else. We also found that the mouth cannot face left in the current setup, and that the air does not noticeably cling to the curved roof.

![speed in the plane through the nozzle for three ducts](images/airflow/01_plane_yz_nozzle.png)

*The v0 duct sends a strong jet down to the nozzle, while the stock duct and the semicircular one do not reach it as well.*

In the simulated airflow comparison, the v0 duct puts more air under the nozzle than either the stock duct or the semicircular one. It also has clear limits, which are listed in [V0_FINDINGS.md](V0_FINDINGS.md).

## What comes next

From the analysis I made a better plan than what v0 turned out to be, and that plan is v1. A split duct that blows from both sides was an early idea, inspired by a duct I had seen online for a different printer. I think v1 has a better chance of getting there.

Looking back, it is a little funny to point the kind of simulation and design search used for aircraft parts at a fan duct for a 2016 printer, I haven't printed one yet, but getting here has been a lot of fun.
