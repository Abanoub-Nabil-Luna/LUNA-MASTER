import { describe, expect, it } from "vitest";
import {
  createDefaultVirtualPropCalibration,
  normalizeVirtualPropCalibration,
  VIRTUAL_PROP_HANDS,
  VIRTUAL_PROP_IDS,
} from "./virtual-prop-calibration.js";

describe("virtual prop calibration schema", () => {
  it("provides a complete finite profile for all props and hands", () => {
    const calibration = createDefaultVirtualPropCalibration();

    expect(calibration.version).toBe(1);
    for (const prop of VIRTUAL_PROP_IDS) {
      for (const hand of VIRTUAL_PROP_HANDS) {
        const profile = calibration.props[prop][hand];
        expect(profile.position).toHaveLength(3);
        expect(profile.rotation).toHaveLength(3);
        expect(profile.target).toHaveLength(3);
        expect([...profile.position, ...profile.rotation, ...profile.target].every(Number.isFinite)).toBe(true);
      }
    }
    expect(calibration.props.phone.left.target[0]).toBeGreaterThan(0);
    expect(calibration.props.phone.right.target[0]).toBeLessThan(0);
  });

  it("accepts bounded custom transforms and ignores unknown props/hands", () => {
    const calibration = normalizeVirtualPropCalibration({
      version: 999,
      props: {
        phone: {
          right: {
            position: [0.12, -0.08, 0.04],
            rotation: [0.2, -0.3, 0.4],
            target: [-0.4, -0.2, 0.3],
          },
          center: { position: [1, 1, 1] },
        },
        unknown: { right: { position: [0, 0, 0] } },
      },
    });

    expect(calibration.version).toBe(1);
    expect(calibration.props.phone.right).toEqual({
      position: [0.12, -0.08, 0.04],
      rotation: [0.2, -0.3, 0.4],
      target: [-0.4, -0.2, 0.3],
    });
    expect(calibration.props.phone.left.position).toEqual([0, 0.035, 0.035]);
    expect(calibration.props.unknown).toBeUndefined();
  });

  it("clamps extreme values and replaces malformed vectors with safe defaults", () => {
    const calibration = normalizeVirtualPropCalibration({
      props: {
        cup: {
          left: {
            position: [5, -5, 0],
            rotation: [10, 0, 0],
            target: [2, -2, 0],
          },
          right: {
            position: [0, Number.NaN, 0],
            rotation: [0, 0],
            target: "not-a-vector",
          },
        },
      },
    });

    expect(calibration.props.cup.left.position).toEqual([0.25, -0.25, 0]);
    expect(calibration.props.cup.left.rotation[0]).toBeCloseTo(Math.PI);
    expect(calibration.props.cup.left.target).toEqual([0.75, -0.75, 0]);
    expect(calibration.props.cup.right.position).toEqual([0.025, 0.02, 0.025]);
    expect(calibration.props.cup.right.rotation).toEqual([0, 0, 0]);
    expect(calibration.props.cup.right.target).toEqual([-0.18, -0.29, 0.18]);
  });

  it("returns independent snapshots instead of exposing internal defaults", () => {
    const first = createDefaultVirtualPropCalibration();
    first.props.phone.right.position[0] = 0.2;
    const second = createDefaultVirtualPropCalibration();

    expect(second.props.phone.right.position[0]).toBe(0);
  });
});
