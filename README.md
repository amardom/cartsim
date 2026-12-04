# cartffront_sucio

A C++/Python project for simulating CAR-T interactions with tumor cells in 3D and running parallel parameter studies.

The examples below use synthetic parameters and idealized antigen recognition.

## Which tumor cells survive broader antigen targeting?

Three matched simulations compare recognition of antigen A, antigen B, and either antigen in a mixed tumor population. The analysis tracks surviving cells that are outside the recognition policy and those that remain recognizable.

![Single- and dual-antigen recognition in a mixed tumor population](docs/media/antigen-coverage.gif)


## Can residual tumor cells regrow as CAR-T effectors are lost?

Compare 200 retained effectors, 200 effectors subject to loss, and 400 retained effectors against 200 initial tumor cells. Surviving tumor cells can divide, allowing an initial response to be followed by regrowth. The analysis varies effector count and persistence across repeated simulations.

![Initial response and residual tumor regrowth under different effector conditions](docs/media/response-and-regrowth.gif)
