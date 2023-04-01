import blockmap
import config
import path
import util


def astar_test():
    blockmap1 = blockmap.Blockmap(400, -1175, 1500, -180)

    util.log("Reading saved blockmap...")
    blockmap1.read()
    util.log(blockmap1.chunkCount(), "chunks loaded")

    p1 = (1431, 144, -980)
    p2 = (1426, 120, -991)
    p3 = (547, 87, -565)
    p4 = (553, 75, -509)

    util.log("Running A*...")
    # pfinder = fast_astar.AstarTask(p1, True, blockmap1)

    # path = pfinder.run(60, p2)

    # print(pfinder.get_dist(p2))
    # print(path)
    print(path._get_path(p1, p2, blockmap1, 0))


if __name__ == "__main__":
    config.DEBUG = True
    astar_test()
