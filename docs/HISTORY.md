# How this started and how it got to v0

## Prints that fuse and sag

I have been having issues with my new printer. Some of the things I wanted to print were failing. Like a fuzzy skin test or a small fidget toy. Too much plastic would build up and smoosh around and fuse parts or cause the nozzle to crash into the print. Decorative things like small figures came out fine, but print-in-place fidget toys fused together more often than not. At first I was chasing bed leveling and the bed mesh generation, and pressure advance. I went down a lot of rabbit holes. I moved the firmware from its ten-year-old prebuilt Marlin build to Klipper, and that got pressure advance and a bed mesh to actually work. I calibrated everything and checked it all up and down. The prints did get better, but the fidgets kept fusing. 

While researching and trying things I figured it was time to really figure out the part cooling. The current fan shroud is a semicircular third-party thing someone made, and it points the air more at the bed than at the part. The previous owner fitted it after accidentally melting the stock duct against the heater block. Over the years it has melted and warped as well, getting even less air on the part. I ran some print towers that incremented the fan speed and barely saw a difference, and only at 100%. It could not bridge and it was really stringy.

## A niche printer and a missing part

The printer is an E3D BigBox Hybrid Pro from 2016, and it came with a couple of tubs of filament. Really the filament is worth more than the printer would have sold for. It is my first printer, and I like that it is open source. My girlfriend is studying product design and uses 3D printers at work, so we wanted one at home anyway. The previous owner said it has run great for the last five years and he hasn't needed to tweak it since. And it does work, I got the fidget toys and fuzzy print tests working on the old Marlin firmware. It just required modifications to the model and that felt a bit like cheating. And the little figures I tried worked even if the supports were more attached than they should have been.

Since it's all open source and the files are online I was going to just print a new stock duct. In the process of flashing Klipper and searching through the files I had found the old manual on the Internet Archive. I had Claude scrape that and convert it into a markdown version and I put it on [GitHub](https://github.com/jeottesen/e3d-big-box-manual-rebuild). While looking through the STEP files I had Claude help me match them to the part names in the manual too. But after going through every model, there was no shroud for the single-nozzle Hybrid Pro. One existed, since I still have the melted original, but it must not have been included with the files. The semicircular shroud that it came with was on Thingiverse but I didn't think it would really change that much. I wanted to get something better. I looked at other fan projects like the HeroMe, a popular family of fan ducts and mounts, but this printer is too niche for it to be compatible. I'd have to remake the mounting bracket and that seemed less fun than building and designing a new fan in an incredibly overkill fashion.

## Searching for a duct

I started thinking that maybe I could have Claude design a parametric duct in code CAD. Then I could run airflow simulations on it and search for the best version. I have been picking up, secondhand, some of the CAD and engineering concepts my girlfriend has been learning at university. And honestly if she was guiding the agent it probably would have gotten somewhere better. Or if she made the parametric model and handed it to Claude to search it would have saved a lot of troubleshooting pain. But she is busy with school and it was all incredibly interesting anyway. But back to the issue.

Since I never learned CAD software and my feeble attempts at starting were more frustrating than fun, I had to let Claude try and write all of the code. The first step was getting the printhead itself into the computer. Claude assembled the stock parts through a lot of trial and error, rendering each attempt so I could compare it with the real thing, until the assembly looked good and I could verify its appearance. Really I just said hey go build this and sim it and it tried. But until I started looking at renders of what it was building I wasn't sure it was correct. Once it all looked good and I could trust the assembly was accurate then progress really started to get made. 

![the printhead with the v0 duct in orange](images/glossary/g1_assembly.png)

*The printhead as it is modeled today, with the blower on the right, the nozzle on the left and the v0 duct in orange joining them.*

## The home-grown simulator

The first simulations took a very long time to come back, and it was a while before I found out why: Claude had written its own "lattice-Boltzmann solver". Of course I had no idea what that is. I still don't, honestly. All I know is that it is a type of fluid dynamics simulation. But really what was crazy to me as a software dev was that it wrote its own complicated math thing. There are perfectly good ones that exist out on the internet. With its home-grown version, a run took an hour or two and often ran out of memory, and when it did, it took down the Claude Remote systemd service it was running in. So we stopped and compared the options before settling on OpenLB. After that a run that took over an hour before now takes 20 minutes or less on the CPU. 


## Finally the duct

Once the simulation could be trusted, Claude split the duct off the mount and started building the parametric single-nozzle duct, starting from the stock dual-nozzle one. A design became a list of parameters, and the program turned those numbers into a 3D model. I didn't really give it a lot of direction other than it should be a single version of the dual and the mouth can move and change shape. I also wanted to see what moving the little fin inside the duct would do so I had it make that from parameters too. How well it followed that and implemented it I really can't say. I didn't have it limit-test the model to find its capabilities.

Once we could generate a model from parameters it was time to search for the best numbers. Having learned a lesson, I asked Claude to use something that already existed rather than write its own. For whatever reason we settled on Optuna. We ran the search several times, and each round changed the design a little and sharpened what we were asking it to solve for. The stock dual duct had a fin inside that steers the air, and so does the melted original, but over the first set of rounds the fin drifted until it was gone.

Later rounds fixed problems like that one by one. A design review found that in some batches the duct's surface folded over itself near the flange, so those batches were rerun once the builder was fixed. I also had Claude swap the flat bed under the nozzle for a cone, because I figured a real print rises towards the nozzle as it is built and it might provide better data. At this point the search stopped trying designs that folded or clashed, because it had run sims on broken models before and got very confused. Now bad models were thrown out before any simulation was spent on them. I think there were about 200 searched designs with around 50 or so simulated over the course of the week while fixing the code as it got more data. The best result moved the mouth closer to the bed and made the mouth smaller, and I think it looks pretty aerodynamic.

![the outer shell and the air passage of a parametric duct](images/builder/06_solid.png)

*One duct as the program builds it: the printed shell on the left and the air passage inside it on the right.*

## Tidying up before looking closer

At this point I wanted to see the code and I had Claude push it all to a private repository. And lo and behold it was unreadable garbage. Functions with around 20 parameters, a mountain of scripts with no documentation, variable names that are one or two letters and one- or two-word function and script names. There was no way I could even tell where to begin running it myself. It was clear that Claude needed standards. I added a bunch of good software design standards into the CLAUDE.md file. It covered clean code, tests, pipelines and readability and so on. I think one of the better lines in it is "Write code you would be proud to hand to a senior engineer". After that I had it add the tools to run the linter and do the bare minimum to get it working so it could get some feedback on its code. At the same time I put an old 1070 Ti into the machine it was running on and that made the sim about 5 times faster and just as accurate.

## What v0 turned out to be

With tools I could finally trust, I went back and analyzed the duct the searches had produced, which I dubbed v0: its mouth, its path and its airflow.

The biggest lesson was that the aim of the jet matters more than anything else, more than how close the mouth sits to the nozzle. I also worked with it to analyze the limits of the design. It is pretty limited. For example, its mouth cannot turn to face left at all. Somehow somewhere something called the Coanda effect came up. Apparently it's where a jet clings to a nearby curved surface, changing the direction the air goes. I had Claude look for it and it found that for the v0 the air does not noticeably cling to the curved roof of the mouth. In the simulated comparison, v0 puts more air under the nozzle than either the stock duct or the semicircular one.

![air speed in a side section through the nozzle for three ducts](images/airflow/01_plane_yz_nozzle.png)

*The v0 duct sends a strong jet straight under the nozzle tip, while the air from the stock and semicircular ducts arrives low and weak or hits the side of the cone.*

I had Claude document this and the other limits in [FINDINGS_0.1.0.md](single-duct/FINDINGS_0.1.0.md).

## Where it goes next

After all that I now have a printer duct. I made it in the most overly complicated data-driven way I probably could have. But it does work, I redid the incremental fan test tower and it dramatically improved. Past 40% fan or so each section looks better than the last. The tests are documented in the release. I don't think I'm done though, the parts that don't get airflow still don't print as well. It's even visible in the tower, some of the bridges that faced away from the airflow are broken even in the top layers. There is a claw fan shroud design I saw that blows air at both ends of the print. I wanted this to become that design but it's reached its limit. So I am going to start fresh but with a better plan and software standards from the start. I am going to have Claude research techniques used in the aviation industry to create better geometries, so the duct can point at the nozzle from anywhere around it, even if that is an impractical shape. I'm going to have it run cleaner simulations with better defined boundaries. Hopefully by the end I have the perfect data-driven fan design for my printer. I'm doing this because it's incredibly fascinating what AI is able to do and where it goes wrong, and it's really funny to try to use complicated techniques based on NASA and aircraft designs to make a tiny little custom fan duct for my weird niche printer. 
